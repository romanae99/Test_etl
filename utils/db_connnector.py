# =============================================================================
# utils/db_connector.py
# Gestión de conexiones a base de datos (PostgreSQL / SQLite)
# =============================================================================

import logging
from contextlib import contextmanager
from config.settings import DATABASE

logger = logging.getLogger("etl")


def get_connection():
    """
    Devuelve una conexión activa según el engine configurado.
    Soporta: postgresql, mysql, sqlite.
    """
    engine = DATABASE["engine"]

    if engine == "postgresql":
        return _connect_postgresql()
    elif engine == "mysql":
        return _connect_mysql()
    elif engine == "sqlite":
        return _connect_sqlite()
    else:
        raise ValueError(f"Engine no soportado: '{engine}'")


@contextmanager
def managed_connection():
    """
    Context manager: abre conexión, hace commit/rollback automático y la cierra.

    Uso:
        with managed_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(...)
    """
    conn = get_connection()
    try:
        yield conn
        conn.commit()
        logger.debug("Transacción confirmada (commit)")
    except Exception as e:
        conn.rollback()
        logger.error(f"Error en transacción, rollback ejecutado: {e}")
        raise
    finally:
        conn.close()
        logger.debug("Conexión cerrada")


# ------------------------------------------------------------------
# Conexiones específicas por engine
# ------------------------------------------------------------------

def _connect_postgresql():
    try:
        import psycopg2
        conn = psycopg2.connect(
            host=DATABASE["host"],
            port=DATABASE["port"],
            dbname=DATABASE["name"],
            user=DATABASE["user"],
            password=DATABASE["password"],
        )
        logger.debug(f"Conectado a PostgreSQL → {DATABASE['host']}:{DATABASE['port']}/{DATABASE['name']}")
        return conn
    except ImportError:
        raise ImportError("Instala psycopg2: pip install psycopg2-binary")


def _connect_mysql():
    try:
        import mysql.connector
        conn = mysql.connector.connect(
            host=DATABASE["host"],
            port=DATABASE["port"],
            database=DATABASE["name"],
            user=DATABASE["user"],
            password=DATABASE["password"],
        )
        logger.debug(f"Conectado a MySQL → {DATABASE['host']}:{DATABASE['port']}/{DATABASE['name']}")
        return conn
    except ImportError:
        raise ImportError("Instala mysql-connector-python: pip install mysql-connector-python")


def _connect_sqlite():
    import sqlite3
    db_path = f"{DATABASE['name']}.db"
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    logger.debug(f"Conectado a SQLite → {db_path}")
    return conn