import asyncio
import logging
import sys
import os
from dotenv import load_dotenv
from aiohttp import web

from src.bot import setup_bot, dp
from src.redis import check_redis_health, close_redis
from src.database import init_schema, close_db
from src.handlers import routers
from src.services.wingman import wingman_worker

async def handle_ping(request: web.Request) -> web.Response:
    """Minimal response for UptimeRobot ping check."""
    return web.Response(text="200 OK", status=200)

async def start_web_server() -> web.AppRunner:
    """Start passive HTTP server on port 8000."""
    app = web.Application()
    app.router.add_get("/", handle_ping)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", 8000)
    await site.start()
    logging.info("Passive HTTP server started on 0.0.0.0:8000")
    return runner

async def main() -> None:
    logging.info("Starting JalaBot...")
    web_runner = None
    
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
            
        # Start the passive web server
        try:
            web_runner = await start_web_server()
        except Exception as e:
            logging.error(f"Failed to start passive web server: {e}")
            
        # Start the AI Wingman background worker
        wingman_task = asyncio.create_task(wingman_worker(bot))
        
        # Drop pending updates and start polling
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
        
        # Cancel background tasks when polling stops
        wingman_task.cancel()
    finally:
        if web_runner:
            await web_runner.cleanup()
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
