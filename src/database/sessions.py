import logging
from src.database import get_db_client

logger = logging.getLogger(__name__)

async def create_session_log(user_a: int, user_b: int, status: str = 'open') -> bool:
    """Log a matched session in Turso."""
    client = get_db_client()
    try:
        await client.execute(
            """
            INSERT INTO sessions_history (user_a, user_b, status)
            VALUES (?, ?, ?)
            """,
            [user_a, user_b, status]
        )
        return True
    except Exception as e:
        logger.error(f"Error creating session log for {user_a} and {user_b}: {e}")
        return False

async def close_session_log(user_a: int, user_b: int) -> bool:
    """Update a session log to 'closed' in Turso."""
    client = get_db_client()
    try:
        # Since we might not know which user was user_a or user_b in the row,
        # we update the row where they are paired in either order and status='open'.
        await client.execute(
            """
            UPDATE sessions_history
            SET status = 'closed'
            WHERE status = 'open' 
            AND ((user_a = ? AND user_b = ?) OR (user_a = ? AND user_b = ?))
            """,
            [user_a, user_b, user_b, user_a]
        )
        return True
    except Exception as e:
        logger.error(f"Error closing session log for {user_a} and {user_b}: {e}")
        return False
