import logging
from typing import Optional, Dict, Any
from src.database import get_db_client

logger = logging.getLogger(__name__)

async def get_user(telegram_id: int) -> Optional[Dict[str, Any]]:
    """Fetch a user by their telegram_id."""
    client = get_db_client()
    try:
        result = await client.execute(
            "SELECT telegram_id, bio, age, gender, hobbies, interests, premium_status FROM users WHERE telegram_id = ?",
            [telegram_id]
        )
        if result.rows:
            row = result.rows[0]
            return {
                "telegram_id": row[0],
                "bio": row[1],
                "age": row[2],
                "gender": row[3],
                "hobbies": row[4],
                "interests": row[5],
                "premium_status": row[6],
            }
        return None
    except Exception as e:
        logger.error(f"Error fetching user {telegram_id}: {e}")
        return None

async def create_user(telegram_id: int, age: int, gender: str, bio: str, hobbies: str, interests: str) -> bool:
    """Create a new user in the database."""
    client = get_db_client()
    try:
        await client.execute(
            """
            INSERT INTO users (telegram_id, age, gender, bio, hobbies, interests)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [telegram_id, age, gender, bio, hobbies, interests]
        )
        return True
    except Exception as e:
        logger.error(f"Error creating user {telegram_id}: {e}")
        return False
