import asyncio
import time
import logging
from aiogram import Bot

from src.redis import get_redis_client
from src.services.ai import generate_wingman_prompt

logger = logging.getLogger(__name__)

async def _process_wingman_for_session(bot: Bot, redis, session_key: str) -> None:
    """Check a single session and trigger Wingman if silence exceeds 60s."""
    try:
        # Extract telegram_id from key
        telegram_id = int(session_key.decode('utf-8').split(':')[-1])
        
        last_message_at_raw = await redis.hget(session_key, "last_message_at")
        if not last_message_at_raw:
            return
            
        last_message_at = int(last_message_at_raw)
        current_time = int(time.time())
        
        # Check if silence is greater than 60 seconds
        if (current_time - last_message_at) > 60:
            partner_id_raw = await redis.hget(session_key, "partner")
            if not partner_id_raw:
                return
            partner_id = int(partner_id_raw)
            
            # To avoid double-processing (since both users have an active key),
            # we only process when the telegram_id is the smaller of the two.
            if telegram_id > partner_id:
                return
                
            log_key = f"chat:log:{telegram_id}_{partner_id}"
            
            # Fetch last 10 messages (Redis LRANGE gets items, we reverse them to be chronological)
            raw_logs = await redis.lrange(log_key, 0, 9)
            
            # raw_logs are returned [newest, ..., oldest] due to LPUSH, so reverse it
            raw_logs.reverse() 
            
            chat_log_str = "\n".join([log.decode('utf-8') for log in raw_logs])
            
            # Ask Gemini for an icebreaker/roast
            wingman_message = await generate_wingman_prompt(chat_log_str)
            
            formatted_message = f"🤖 <b>AI Wingman</b>\n\n{wingman_message}"
            
            # Send to both users
            for target_id in (telegram_id, partner_id):
                try:
                    await bot.send_message(
                        chat_id=target_id,
                        text=formatted_message,
                        parse_mode="HTML"
                    )
                except Exception as send_err:
                    logger.warning(f"Wingman failed to send message to {target_id}: {send_err}")
            
            # Reset the silence timer so we don't spam them
            new_time = str(int(time.time()))
            await redis.hset(f"session:active:{telegram_id}", "last_message_at", new_time)
            await redis.hset(f"session:active:{partner_id}", "last_message_at", new_time)
            
            logger.info(f"AI Wingman triggered for session {telegram_id}-{partner_id}")

    except Exception as e:
        logger.error(f"Error processing wingman for session {session_key}: {e}")

async def wingman_worker(bot: Bot) -> None:
    """
    Background worker that runs every 15 seconds.
    Scans for active sessions and triggers AI Wingman if there is > 60s silence.
    """
    logger.info("AI Wingman background worker started.")
    redis = get_redis_client()
    
    while True:
        try:
            # We use SCAN instead of KEYS to avoid blocking Redis
            # redis-py's scan_iter yields keys matching the pattern asynchronously
            async for key in redis.scan_iter(match="session:active:*", count=100):
                # Ensure each session check is isolated and cannot crash the loop
                await _process_wingman_for_session(bot, redis, key)
                
        except asyncio.CancelledError:
            logger.info("AI Wingman background worker cancelled.")
            break
        except Exception as e:
            # Catch-all to prevent the while loop from dying
            logger.error(f"Critical error in wingman_worker loop: {e}")
            
        # Wait 15 seconds before scanning again
        await asyncio.sleep(15)
