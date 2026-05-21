import os
import sys
import logging
import redis.asyncio as redis


logger = logging.getLogger(__name__)

# Global Redis client instance
_redis_client = None

def get_redis_client() -> redis.Redis:
    """
    Initialize and return the async Redis client using environment variables.
    Implements a singleton pattern for the client instance.
    """
    global _redis_client
    if _redis_client is not None:
        return _redis_client

    host = os.getenv("REDIS_HOST", "localhost")
    port_str = os.getenv("REDIS_PORT", "6379")
    password = os.getenv("REDIS_PASSWORD")
    
    try:
        port = int(port_str)
    except ValueError:
        logger.error(f"Invalid REDIS_PORT '{port_str}'. Defaulting to 6379.")
        port = 6379

    url = f"rediss://:{password}@{host}:{port}"
    _redis_client = redis.from_url(
        url,
        decode_responses=True, # Return strings instead of bytes
        max_connections=20,    # Prevent queue flooding/OOM limits 
        health_check_interval=30
    )
    return _redis_client

async def check_redis_health() -> bool:
    """
    Ping the Redis server to verify the connection is healthy.
    Returns True if healthy, False otherwise.
    """
    client = get_redis_client()
    try:
        ping_result = await client.ping()
        if ping_result:
            logger.info("Redis connection health check passed.")
            return True
        else:
            logger.error("Redis ping returned False.")
            return False
    except Exception as e:
        logger.error(f"Redis connection health check failed: {e}")
        return False

async def close_redis() -> None:
    """
    Close the Redis connection pool gracefully.
    """
    global _redis_client
    if _redis_client is not None:
        await _redis_client.aclose()
        _redis_client = None
        logger.info("Redis connection closed.")
