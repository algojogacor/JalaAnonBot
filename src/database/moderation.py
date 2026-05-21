import logging
from src.database import get_db_client

logger = logging.getLogger(__name__)

async def create_report(reporter_id: int, reported_id: int, reason: str) -> bool:
    """Log a report in Turso."""
    client = get_db_client()
    try:
        await client.execute(
            """
            INSERT INTO reports (reporter_id, reported_id, reason)
            VALUES (?, ?, ?)
            """,
            [reporter_id, reported_id, reason]
        )
        return True
    except Exception as e:
        logger.error(f"Error creating report from {reporter_id} against {reported_id}: {e}")
        return False

async def create_block(blocker_id: int, blocked_id: int) -> bool:
    """Log a block in Turso to prevent future matching."""
    client = get_db_client()
    try:
        await client.execute(
            """
            INSERT INTO blocks (blocker_id, blocked_id)
            VALUES (?, ?)
            """,
            [blocker_id, blocked_id]
        )
        return True
    except Exception as e:
        logger.error(f"Error creating block from {blocker_id} against {blocked_id}: {e}")
        return False

async def check_if_blocked(user_a: int, user_b: int) -> bool:
    """Check if either user has blocked the other."""
    client = get_db_client()
    try:
        result = await client.execute(
            """
            SELECT 1 FROM blocks
            WHERE (blocker_id = ? AND blocked_id = ?)
               OR (blocker_id = ? AND blocked_id = ?)
            LIMIT 1
            """,
            [user_a, user_b, user_b, user_a]
        )
        return len(result.rows) > 0
    except Exception as e:
        logger.error(f"Error checking block status between {user_a} and {user_b}: {e}")
        return False  # Fail open if DB read fails, though ideally we might want to fail closed.
