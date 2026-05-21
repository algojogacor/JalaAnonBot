import logging
from aiogram import Router, Bot, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.filters.callback_data import CallbackData

from src.redis import get_redis_client
from src.handlers.chat import end_active_session
from src.database.moderation import create_report, create_block

logger = logging.getLogger(__name__)

router = Router()

class ReportAction(CallbackData, prefix="report"):
    reason: str
    reported_id: int

@router.message(Command("report"))
async def report_command(message: Message) -> None:
    """Initiate the report flow for the current or recently active partner."""
    telegram_id = message.from_user.id
    redis = get_redis_client()
    
    # Check active session first
    partner_id_raw = await redis.hget(f"session:active:{telegram_id}", "partner")
    
    # If not active, check if there was a partner within the last 5 minutes
    if not partner_id_raw:
        partner_id_raw = await redis.get(f"session:last_partner:{telegram_id}")
        
    if not partner_id_raw:
        await message.answer("You can only report someone if you are in a chat session or just left one recently (within 5 minutes).")
        return
        
    reported_id = int(partner_id_raw)
    
    builder = InlineKeyboardBuilder()
    reasons = ["Spam", "Vulgar", "Underage", "Other"]
    
    for reason in reasons:
        builder.button(
            text=reason,
            callback_data=ReportAction(reason=reason, reported_id=reported_id)
        )
    # Arrange buttons 2 per row
    builder.adjust(2)
    
    await message.answer(
        "Why are you reporting this user? Please select a reason below. "
        "The chat will be ended immediately after reporting.",
        reply_markup=builder.as_markup()
    )

@router.callback_query(ReportAction.filter())
async def process_report_callback(query: CallbackQuery, callback_data: ReportAction, bot: Bot) -> None:
    """Handle the inline keyboard selection for reporting."""
    reporter_id = query.from_user.id
    redis = get_redis_client()
    
    # Verify they are still in a session or recently left one with the reported user to prevent stale button clicks
    current_partner_raw = await redis.hget(f"session:active:{reporter_id}", "partner")
    recent_partner_raw = await redis.get(f"session:last_partner:{reporter_id}")
    
    is_valid_report = False
    
    if current_partner_raw and int(current_partner_raw) == callback_data.reported_id:
        is_valid_report = True
        # End the active session if they are still connected
        await end_active_session(bot, reporter_id, redis)
    elif recent_partner_raw and int(recent_partner_raw) == callback_data.reported_id:
        is_valid_report = True
        
    if is_valid_report:
        # Create the report
        await create_report(reporter_id, callback_data.reported_id, callback_data.reason)
        
        await query.answer("Report submitted successfully.", show_alert=True)
        # Edit the message to remove the inline keyboard
        await query.message.edit_text(f"✅ Partner reported for: {callback_data.reason}. Type /next to find someone new.")
    else:
        await query.answer("This session has already ended or the user changed.", show_alert=True)
        await query.message.edit_text("❌ Report failed. This chat session is no longer active and the report window expired.")

@router.message(Command("block"))
async def block_command(message: Message, bot: Bot) -> None:
    """Block the current partner and end the session."""
    blocker_id = message.from_user.id
    redis = get_redis_client()
    
    partner_id_raw = await redis.hget(f"session:active:{blocker_id}", "partner")
    if not partner_id_raw:
        await message.answer("You can only block someone if you are currently in a chat session.")
        return
        
    blocked_id = int(partner_id_raw)
    
    # Log the block
    success = await create_block(blocker_id, blocked_id)
    
    if success:
        # End the session
        await end_active_session(bot, blocker_id, redis)
        await message.answer("🚫 User has been blocked. You will not be matched with them again. Type /next to find someone new.")
    else:
        await message.answer("⚠️ There was an error blocking this user. Please try again.")
