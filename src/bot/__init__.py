import os
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

# Global Dispatcher instance
dp = Dispatcher()

def setup_bot() -> Bot:
    """
    Initialize and return the Bot instance.
    The BOT_TOKEN is loaded from the environment variables.
    """
    bot_token = os.getenv("BOT_TOKEN")
    if not bot_token:
        print("Error: BOT_TOKEN environment variable not set.", file=sys.stderr)
        sys.exit(1)
        
    bot = Bot(
        token=bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    
    return bot
