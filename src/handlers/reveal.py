import asyncio
import logging
from aiogram import Router, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.filters.callback_data import CallbackData

from src.redis import get_redis_client

logger = logging.getLogger(__name__)

router = Router()

class RevealAction(CallbackData, prefix="reveal"):
    action: str
    requester_id: int

async def _reveal_timeout_task(bot: Bot, requester_id: int, partner_id: int, message_id: int) -> None:
    """Wait 60 seconds and expire the reveal request if unanswered."""
    try:
        await asyncio.sleep(60)
        redis = get_redis_client()
        key = f"reveal:pending:{requester_id}:{partner_id}"
        
        # Check if the key still exists (meaning it hasn't been answered/deleted/expired in Redis)
        if await redis.exists(key):
            await redis.delete(key)
            
            # Notify requester
            try:
                await bot.send_message(
                    chat_id=requester_id, 
                    text="⏳ Your reveal request expired because your partner didn't respond in time."
                )
            except Exception as e:
                logger.error(f"Failed to notify requester {requester_id} of reveal timeout: {e}")
                
            # Edit the partner's inline keyboard to show it expired
            try:
                await bot.edit_message_text(
                    chat_id=partner_id,
                    message_id=message_id,
                    text="⏳ Reveal request expired."
                )
            except Exception as e:
                logger.error(f"Failed to edit partner {partner_id} message {message_id} on reveal timeout: {e}")
    except Exception as e:
        logger.error(f"Error in reveal timeout task for {requester_id}-{partner_id}: {e}")

@router.message(Command("reveal"))
async def reveal_command(message: Message, bot: Bot) -> None:
    """Initiate a mutual reveal request with the current partner."""
    telegram_id = message.from_user.id
    redis = get_redis_client()
    
    partner_id_raw = await redis.hget(f"session:active:{telegram_id}", "partner")
    if not partner_id_raw:
        await message.answer("You can only use /reveal if you are currently in an active chat session.")
        return
        
    partner_id = int(partner_id_raw)
    key = f"reveal:pending:{telegram_id}:{partner_id}"
    
    # Prevent spamming the request
    if await redis.exists(key):
        await message.answer("You already have a pending reveal request. Please wait for your partner to respond.")
        return
        
    # Set pending status with 60s TTL
    await redis.setex(key, 60, "pending")
    
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Yes", callback_data=RevealAction(action="yes", requester_id=telegram_id))
    builder.button(text="❌ No", callback_data=RevealAction(action="no", requester_id=telegram_id))
    builder.adjust(2)
    
    try:
        sent_msg = await bot.send_message(
            chat_id=partner_id,
            text="🎭 <b>Mutual Reveal</b>\n\nYour partner wants to reveal identities. If you accept, you will both see each other's Telegram profiles.\n\nDo you accept?",
            parse_mode="HTML",
            reply_markup=builder.as_markup()
        )
        
        await message.answer("🎭 Reveal request sent to your partner. They have 60 seconds to respond.")
        
        # Spawn background task to handle timeout
        asyncio.create_task(_reveal_timeout_task(bot, telegram_id, partner_id, sent_msg.message_id))
        
    except Exception as e:
        logger.error(f"Failed to send reveal request from {telegram_id} to {partner_id}: {e}")
        await redis.delete(key)
        await message.answer("Failed to send reveal request. They might have blocked the bot.")

@router.callback_query(RevealAction.filter())
async def process_reveal_callback(query: CallbackQuery, callback_data: RevealAction, bot: Bot) -> None:
    """Handle the partner's Yes/No response to the reveal request."""
    partner_id = query.from_user.id
    requester_id = callback_data.requester_id
    redis = get_redis_client()
    
    key = f"reveal:pending:{requester_id}:{partner_id}"
    
    if not await redis.exists(key):
        await query.answer("This request has expired or was already answered.", show_alert=True)
        await query.message.edit_text("⏳ Reveal request expired.")
        return
        
    # Immediately delete the key so it can't be clicked twice
    await redis.delete(key)
    
    # Verify they are still in an active session together
    active_partner_raw = await redis.hget(f"session:active:{partner_id}", "partner")
    if not active_partner_raw or int(active_partner_raw) != requester_id:
        await query.answer("You are no longer connected to this partner.", show_alert=True)
        await query.message.edit_text("❌ Reveal failed. Chat session ended.")
        return
        
    if callback_data.action == "yes":
        try:
            # Fetch chat profiles to get names and usernames
            requester_chat = await bot.get_chat(requester_id)
            partner_chat = await bot.get_chat(partner_id)
            
            def get_profile_link(chat):
                name = chat.first_name or "Unknown"
                if chat.username:
                    return f"<a href='https://t.me/{chat.username}'>{name}</a> (@{chat.username})"
                return f"<a href='tg://user?id={chat.id}'>{name}</a>"
            
            req_link = get_profile_link(requester_chat)
            part_link = get_profile_link(partner_chat)
            
            # Notify requester
            await bot.send_message(
                chat_id=requester_id,
                text=f"🎉 <b>Identity Revealed!</b>\n\nYour partner accepted! Say hi to {part_link}.",
                parse_mode="HTML"
            )
            
            # Edit partner's message (who clicked yes)
            await query.message.edit_text(
                text=f"🎉 <b>Identity Revealed!</b>\n\nYou accepted! Say hi to {req_link}.",
                parse_mode="HTML"
            )
            await query.answer("You accepted the reveal!")
            
        except Exception as e:
            logger.error(f"Error revealing identities: {e}")
            await query.answer("Error processing reveal.", show_alert=True)
            
    elif callback_data.action == "no":
        # Notify requester
        await bot.send_message(
            chat_id=requester_id,
            text="❌ Your partner declined the reveal request. Keep chatting anonymously!"
        )
        # Edit partner's message
        await query.message.edit_text("❌ You declined the reveal request.")
        await query.answer("You declined the reveal.")
