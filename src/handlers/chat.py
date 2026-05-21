import time
import logging
from aiogram import Router, Bot
from aiogram.types import Message
from aiogram.filters import Command

from src.redis import get_redis_client
from src.database.users import get_user
from src.database.sessions import close_session_log
from src.services.matching import add_to_queue, find_match

logger = logging.getLogger(__name__)

router = Router()

async def end_active_session(bot: Bot, telegram_id: int, redis) -> None:
    """Helper to cleanly end an active session if it exists."""
    partner_id_raw = await redis.hget(f"session:active:{telegram_id}", "partner")
    
    # If the user is just in the queue (no session), we should also remove them from the queue
    # so they don't get matched while not actively looking, or if they spam /stop
    await redis.lrem("queue:basic", 0, telegram_id)
    await redis.lrem("queue:premium", 0, telegram_id)

    if partner_id_raw:
        partner_id = int(partner_id_raw)
        
        # 1. Update Turso history to 'closed'
        await close_session_log(telegram_id, partner_id)
        
        # Save last partner for reporting purposes (TTL 5 minutes)
        await redis.setex(f"session:last_partner:{telegram_id}", 300, partner_id)
        await redis.setex(f"session:last_partner:{partner_id}", 300, telegram_id)
        
        # 2. Delete Redis keys for BOTH
        await redis.delete(f"session:active:{telegram_id}")
        await redis.delete(f"session:active:{partner_id}")
        
        # Cleanup temporary chat logs
        log_key = f"chat:log:{min(telegram_id, partner_id)}_{max(telegram_id, partner_id)}"
        await redis.delete(log_key)
        
        # 3. Notify partner
        try:
            await bot.send_message(partner_id, "⚠️ Your partner has left the chat. Type /next to find someone new.")
        except Exception as e:
            logger.error(f"Failed to notify partner {partner_id} of session end: {e}")

@router.message(Command("stop"))
async def stop_command(message: Message, bot: Bot) -> None:
    """End the current chat session or leave the queue."""
    telegram_id = message.from_user.id
    redis = get_redis_client()
    
    partner_id_raw = await redis.hget(f"session:active:{telegram_id}", "partner")
    
    await end_active_session(bot, telegram_id, redis)
    
    if partner_id_raw:
        await message.answer("You have left the chat. Type /next to find a new partner.")
    else:
        await message.answer("You have left the matching queue. Type /next to search again.")

@router.message(Command("next"))
async def next_command(message: Message, bot: Bot) -> None:
    """End current chat (if any) and immediately find a new partner."""
    telegram_id = message.from_user.id
    redis = get_redis_client()
    
    # 1. Rate Limiting (1 request per 5 seconds)
    rl_key = f"rl:next:{telegram_id}"
    is_rate_limited = await redis.set(rl_key, "1", nx=True, ex=5)
    if not is_rate_limited:
        await message.answer("Please wait a few seconds before searching again.")
        return
        
    # 2. Ensure user exists in database
    user = await get_user(telegram_id)
    if not user:
        await message.answer("Please set up your profile first with /start.")
        return
        
    is_premium = (user.get('premium_status') == 'premium')

    # 3. Clean up any existing session
    await end_active_session(bot, telegram_id, redis)
    
    # 4. Add to queue and attempt match
    await message.answer("🔍 Looking for a partner...")
    await add_to_queue(telegram_id, is_premium)
    
    partner_id = await find_match(telegram_id, is_premium)
    if partner_id:
        # Notify both users
        try:
            await message.answer("🎉 Partner found! Say hi!")
            await bot.send_message(partner_id, "🎉 Partner found! Say hi!")
        except Exception as e:
            logger.error(f"Failed to notify matched users {telegram_id} and {partner_id}: {e}")


@router.message()
async def chat_handler(message: Message) -> None:
    """
    Catch-all handler for anonymous message routing.
    Catches text, photo, sticker, voice, video, etc.
    """
    # Ignore any unknown commands so they aren't forwarded
    if message.text and message.text.startswith('/'):
        return

    telegram_id = message.from_user.id
    redis = get_redis_client()
    
    partner_id_raw = await redis.hget(f"session:active:{telegram_id}", "partner")
    if not partner_id_raw:
        await message.answer("You are not connected to anyone. Type /next to find a partner.")
        return
        
    # Rate Limiting (max 3 messages per 5 seconds per user)
    rl_key = f"rl:chat:{telegram_id}"
    count = await redis.incr(rl_key)
    if count == 1:
        await redis.expire(rl_key, 5)
        
    if count > 3:
        if count == 4:
            await message.answer("⚠️ You are sending messages too fast.")
        return
        
    partner_id = int(partner_id_raw)
    current_time = str(int(time.time()))
    
    try:
        # Send copy prevents 'forwarded from' headers, keeping it anonymous.
        # It handles all types: text, photo, sticker, video, voice.
        await message.copy_to(chat_id=partner_id)
        
        # Update last_message_at for both sides (useful for AI Wingman trigger)
        await redis.hset(f"session:active:{telegram_id}", "last_message_at", current_time)
        await redis.hset(f"session:active:{partner_id}", "last_message_at", current_time)
        
        # Log message text for AI Wingman Context (only text for now, keep to 10 lines)
        if message.text:
            log_key = f"chat:log:{min(telegram_id, partner_id)}_{max(telegram_id, partner_id)}"
            log_entry = f"User {telegram_id}: {message.text}"
            await redis.lpush(log_key, log_entry)
            await redis.ltrim(log_key, 0, 9)
        
    except TypeError:
        # Fallback if a specific message type is entirely unsupported by copy_to
        await message.answer("Sorry, this type of message cannot be sent.")
    except Exception as e:
        logger.error(f"Failed to copy message from {telegram_id} to {partner_id}: {e}")
