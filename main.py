import asyncio
import logging
import sys
import os
from dotenv import load_dotenv

from src.bot import setup_bot, dp
from src.redis import check_redis_health, close_redis
from src.database import init_schema, close_db
from src.handlers import routers
from src.services.wingman import wingman_worker

async def main() -> None:
    logging.info("Starting JalaBot...")
    
    try:
        # Check Redis health before proceeding
        redis_healthy = await check_redis_health()
        if not redis_healthy:
            logging.critical("Cannot connect to Redis. JalaBot cannot start properly.")
            sys.exit(1)
            
        # Initialize Database Schema
        try:
            await init_schema()
        except Exception:
            logging.critical("Failed to initialize Database Schema. JalaBot cannot start properly.")
            sys.exit(1)
            
        bot = setup_bot()
        
        # Register all handlers
        for router in routers:
            dp.include_router(router)
            
        # Start the AI Wingman background worker
        wingman_task = asyncio.create_task(wingman_worker(bot))
        
        # Drop pending updates and start polling
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
        
        # Cancel background tasks when polling stops
        wingman_task.cancel()
    finally:
        await close_db()
        await close_redis()

if __name__ == "__main__":
    load_dotenv()
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        stream=sys.stdout
    )
    
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("JalaBot stopped gracefully.")
