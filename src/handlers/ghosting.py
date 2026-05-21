import logging
from aiogram import Router, Bot
from aiogram.types import Message
from aiogram.filters import Command

from src.redis import get_redis_client
from src.database.users import get_user
from src.services.ai import analyze_chat_log

logger = logging.getLogger(__name__)

router = Router()

@router.message(Command("analyze"))
async def analyze_command(message: Message) -> None:
    """Analyze the previous chat log (Ghosting Insurance)."""
    telegram_id = message.from_user.id
    redis = get_redis_client()
    
    # 1. Check premium status from Turso
    user = await get_user(telegram_id)
    if not user or user.get('premium_status') != 'premium':
        await message.answer(
            "🔒 <b>Ghosting Insurance is a Premium feature!</b>\n\n"
            "Upgrade to Premium to get AI-powered insights on why your chats "
            "went cold and how to improve your conversation skills.\n\n"
            "<i>(Payment integration coming soon!)</i>",
            parse_mode="HTML"
        )
        return

    # 2. Check if they are currently in a session
    active_partner = await redis.hget(f"session:active:{telegram_id}", "partner")
    if active_partner:
        await message.answer("You are currently in an active session. /analyze is only available after the chat ends.")
        return
        
    # 3. Check for recent partner (within 5 minutes)
    last_partner_raw = await redis.get(f"session:last_partner:{telegram_id}")
    if not last_partner_raw:
        await message.answer("You can only use /analyze within 5 minutes after a chat session ends.")
        return
        
    partner_id = int(last_partner_raw)
    
    # 4. Fetch the chat log
    log_key = f"chat:log:{min(telegram_id, partner_id)}_{max(telegram_id, partner_id)}"
    raw_logs = await redis.lrange(log_key, 0, -1)
    
    if not raw_logs:
        await message.answer("There is no chat history to analyze. It seems neither of you sent a message!")
        return
        
    await message.answer("🔍 Analyzing your conversation... Please wait a moment.")
        
    # 5. Parse logs
    # Logs are stored newest to oldest due to LPUSH, so we reverse them
    raw_logs.reverse()
    
    chat_lines = []
    for log in raw_logs:
        log_str = log.decode('utf-8')
        # Format "User X: message" to "You: message" or "Partner: message" for better AI context
        if log_str.startswith(f"User {telegram_id}:"):
            chat_lines.append(log_str.replace(f"User {telegram_id}:", "You:", 1))
        elif log_str.startswith(f"User {partner_id}:"):
            chat_lines.append(log_str.replace(f"User {partner_id}:", "Partner:", 1))
        else:
            chat_lines.append(log_str)
            
    chat_log_str = "\n".join(chat_lines)
    
    # 6. Call AI for analysis
    analysis_result = await analyze_chat_log(chat_log_str)
    
    # 7. Return analysis
    await message.answer(
        f"🕵️‍♂️ <b>Ghosting Insurance Analysis</b>\n\n{analysis_result}",
        parse_mode="HTML"
    )
