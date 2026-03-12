import contextlib
import mysql.connector
from mysql.connector import pooling
from contextlib import contextmanager
import threading
import config

_pool = None
_pool_lock = threading.Lock()


def init_db_pool():
    global _pool
    with _pool_lock:
        if _pool is None:
            _pool = pooling.MySQLConnectionPool(
                pool_name=config.DB_POOL_NAME,
                pool_size=config.DB_POOL_SIZE,
                host=config.DB_HOST,
                user=config.DB_USER,
                password=config.DB_PASSWORD,
                database=config.DB_NAME,
                autocommit=False,
            )


@contextmanager
def get_conn():
    """Context manager that yields a pooled connection and ensures close/rollback on error."""
    global _pool
    if _pool is None:
        init_db_pool()
    conn = _pool.get_connection()
    try:
        yield conn
        # commit should be handled by callers when needed
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        raise
    finally:
        try:
            conn.close()
        except Exception:
            pass


# Compatibility helper: mimic mysql.connector.connect(...) used across the codebase
# refactor-note: this provides a pool-backed replacement for direct mysql.connector.connect calls
def compat_connect(*args, **kwargs):
    if _pool is None:
        init_db_pool()
    # Return a pooled connection instance (has close())
    return _pool.get_connection()
