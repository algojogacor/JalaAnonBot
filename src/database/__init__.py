import os
import sys
import logging
import asyncio

try:
    import libsql
except ImportError:
    import libsql_experimental as libsql

logger = logging.getLogger(__name__)

class LibsqlResultSet:
    """
    A compatible result set object that matches the libsql_client ResultSet interface.
    """
    def __init__(self, rows):
        self.rows = rows

class AsyncLibsqlClient:
    """
    An async wrapper over the synchronous libsql connection object.
    Provides backward compatibility with the libsql_client library interface.
    """
    def __init__(self, conn):
        self._conn = conn
        self._closed = False

    @property
    def closed(self) -> bool:
        return self._closed

    async def execute(self, sql: str, parameters=None):
        if parameters is None:
            parameters = ()
        else:
            parameters = tuple(parameters)
        
        def _run():
            cursor = self._conn.execute(sql, parameters)
            rows = cursor.fetchall()
            sql_upper = sql.strip().upper()
            if any(sql_upper.startswith(keyword) for keyword in ("INSERT", "UPDATE", "DELETE", "REPLACE")):
                self._conn.commit()
            return LibsqlResultSet(rows)

        return await asyncio.to_thread(_run)

    async def batch(self, statements):
        def _run():
            self._conn.execute("BEGIN TRANSACTION")
            try:
                for stmt in statements:
                    if isinstance(stmt, str):
                        self._conn.execute(stmt)
                    else:
                        sql = stmt[0]
                        params = tuple(stmt[1]) if len(stmt) > 1 else ()
                        self._conn.execute(sql, params)
                self._conn.commit()
            except Exception:
                self._conn.execute("ROLLBACK")
                raise
        return await asyncio.to_thread(_run)

    def close(self):
        self._conn.close()
        self._closed = True

# Global client connection instance wrapper
_db_client: AsyncLibsqlClient | None = None

def get_db_client() -> AsyncLibsqlClient:
    """
    Initialize and return the libsql connection wrapper instance.
    Uses TURSO_DATABASE_URL and TURSO_AUTH_TOKEN from environment variables.
    """
    global _db_client
    if _db_client is not None and not _db_client.closed:
        return _db_client

    url = os.getenv("TURSO_DATABASE_URL")
    auth_token = os.getenv("TURSO_AUTH_TOKEN")
    
    if not url:
        logger.error("TURSO_DATABASE_URL environment variable is not set.")
        sys.exit(1)
        
    if not auth_token:
        logger.warning("TURSO_AUTH_TOKEN is not set. Assuming local sqlite or unauthenticated access.")

    # Convert wss:// to libsql:// to support remote connections in libsql-experimental
    if url.startswith("wss://"):
        url = "libsql://" + url[6:]

    raw_conn = libsql.connect(database=url, auth_token=auth_token)
    _db_client = AsyncLibsqlClient(raw_conn)
    return _db_client

async def init_schema() -> None:
    """
    Initialize the Turso database schema.
    Creates necessary tables if they do not exist.
    """
    client = get_db_client()
    
    logger.info("Initializing Turso database schema...")
    try:
        await client.batch([
            """
            CREATE TABLE IF NOT EXISTS users (
                telegram_id INTEGER PRIMARY KEY,
                bio TEXT,
                age INTEGER,
                gender TEXT,
                hobbies TEXT,
                interests TEXT,
                premium_status TEXT DEFAULT 'basic'
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS sessions_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_a INTEGER NOT NULL,
                user_b INTEGER NOT NULL,
                status TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_a) REFERENCES users(telegram_id),
                FOREIGN KEY(user_b) REFERENCES users(telegram_id)
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reporter_id INTEGER NOT NULL,
                reported_id INTEGER NOT NULL,
                reason TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(reporter_id) REFERENCES users(telegram_id),
                FOREIGN KEY(reported_id) REFERENCES users(telegram_id)
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS blocks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                blocker_id INTEGER NOT NULL,
                blocked_id INTEGER NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(blocker_id) REFERENCES users(telegram_id),
                FOREIGN KEY(blocked_id) REFERENCES users(telegram_id)
            );
            """
        ])
        logger.info("Database schema initialization complete.")
    except Exception as e:
        logger.error(f"Failed to initialize database schema: {e}")
        raise

async def close_db() -> None:
    """
    Close the database connection gracefully.
    """
    global _db_client
    if _db_client is not None and not _db_client.closed:
        _db_client.close()
        _db_client = None
        logger.info("Turso database connection closed.")
