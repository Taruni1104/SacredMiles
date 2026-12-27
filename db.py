import os
from contextlib import contextmanager

try:
    import mysql.connector
except ImportError:
    mysql = None
else:
    mysql = mysql.connector


class DatabaseConfigurationError(RuntimeError):
    pass


MYSQL_ENV_NAMES = {
    "MYSQL_HOST": ("MYSQL_HOST", "MYSQLHOST"),
    "MYSQL_PORT": ("MYSQL_PORT", "MYSQLPORT"),
    "MYSQL_DATABASE": ("MYSQL_DATABASE", "MYSQLDATABASE"),
    "MYSQL_USER": ("MYSQL_USER", "MYSQLUSER"),
    "MYSQL_PASSWORD": ("MYSQL_PASSWORD", "MYSQLPASSWORD"),
}


def get_mysql_setting(name, default=None):
    for variable in MYSQL_ENV_NAMES[name]:
        value = os.getenv(variable)
        if value is not None:
            return value
    return default


def get_connection():
    if mysql is None:
        raise DatabaseConfigurationError("Install mysql-connector-python to enable MySQL.")

    required = ("MYSQL_HOST", "MYSQL_DATABASE", "MYSQL_USER")
    missing = [name for name in required if not get_mysql_setting(name)]
    if os.getenv("FLASK_ENV") == "production" and not get_mysql_setting("MYSQL_PASSWORD"):
        missing.append("MYSQL_PASSWORD")
    if missing:
        raise DatabaseConfigurationError(
            "Missing MySQL configuration: " + ", ".join(missing)
        )

    try:
        port = int(get_mysql_setting("MYSQL_PORT", "3306"))
    except ValueError as error:
        raise DatabaseConfigurationError("MYSQL_PORT must be an integer.") from error

    return mysql.connect(
        host=get_mysql_setting("MYSQL_HOST"),
        port=port,
        database=get_mysql_setting("MYSQL_DATABASE"),
        user=get_mysql_setting("MYSQL_USER"),
        password=get_mysql_setting("MYSQL_PASSWORD", ""),
        connection_timeout=5,
    )


@contextmanager
def db_cursor(dictionary=False):
    connection = get_connection()
    cursor = None
    try:
        cursor = connection.cursor(dictionary=dictionary, buffered=True)
        yield connection, cursor
    finally:
        try:
            if cursor is not None:
                cursor.close()
        finally:
            connection.close()
