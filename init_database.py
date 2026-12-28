"""One-time initialization for a newly provisioned SacredMiles MySQL database.

Never accepts secrets via command arguments or writes them to logs.  The runtime
uses a separate account which can read/write app data but not administer MySQL.
"""
import os
import re
import time
from pathlib import Path

from db import get_connection, get_mysql_setting, mysql

EXPECTED_TABLES = frozenset({
    'destinations', 'itineraries', 'users', 'saved_trips', 'user_bucket_list',
    'trip_expenses', 'otp_verifications', 'otp_rate_limits', 'service_offers',
    'curator_requests', 'travel_costs', 'transport_schedules', 'destination_price_reports',
})


def verified_schema_statements():
    schema = Path(__file__).resolve().parent / 'database' / 'schema.sql'
    content = '\n'.join(line for line in schema.read_text(encoding='utf-8').splitlines()
                        if not line.lstrip().startswith('--'))
    statements = [part.strip() for part in content.split(';') if part.strip()]
    names = set()
    for statement in statements:
        match = re.match(r'CREATE\s+TABLE\s+IF\s+NOT\s+EXISTS\s+([a-z_]+)\s*\(', statement, re.I)
        if not match or match.group(1) not in EXPECTED_TABLES:
            raise RuntimeError('Unexpected schema statement; initialization stopped.')
        names.add(match.group(1))
    if names != EXPECTED_TABLES or len(statements) != len(EXPECTED_TABLES):
        raise RuntimeError('Schema manifest differs from expected app tables.')
    return statements


def bootstrap_database():
    if mysql is None:
        raise RuntimeError('MySQL connector unavailable.')
    host = get_mysql_setting('MYSQL_HOST')
    db_name = get_mysql_setting('MYSQL_DATABASE')
    app_user = get_mysql_setting('MYSQL_USER')
    app_password = get_mysql_setting('MYSQL_PASSWORD')
    root_password = os.getenv('DB_BOOTSTRAP_ROOT_PASSWORD')
    if not host or not db_name or not re.fullmatch(r'[A-Za-z0-9_]+', db_name):
        raise RuntimeError('Invalid database configuration.')
    if app_user != 'sacredmiles_app' or not app_password or len(app_password) < 32 or not root_password:
        raise RuntimeError('Dedicated app user and bootstrap credentials required.')
    statements = verified_schema_statements()
    for attempt in range(12):
        try:
            connection = mysql.connect(host=host, port=int(get_mysql_setting('MYSQL_PORT', '3306')),
                                       database=db_name, user='root', password=root_password,
                                       connection_timeout=5)
            break
        except mysql.Error:
            if attempt == 11:
                raise RuntimeError('Could not connect to MySQL for initialization.') from None
            time.sleep(2)
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s', (db_name,))
            existing = {row[0] for row in cursor.fetchall()}
            if existing - EXPECTED_TABLES:
                raise RuntimeError('Unexpected pre-existing tables; will not initialize this database.')
            for statement in statements:
                cursor.execute(statement)
            cursor.execute("CREATE USER IF NOT EXISTS 'sacredmiles_app'@'%' IDENTIFIED BY %s", (app_password,))
            cursor.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON `{db_name}`.* TO 'sacredmiles_app'@'%'")
        connection.commit()
    finally:
        connection.close()
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute('SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s', (db_name,))
            if not EXPECTED_TABLES.issubset({row[0] for row in cursor.fetchall()}):
                raise RuntimeError('Application user cannot access the expected schema.')
    print('SacredMiles database initialized; 13 tables and dedicated runtime account verified.', flush=True)


if __name__ == '__main__':
    try:
        bootstrap_database()
    except Exception:
        # Do not include server exceptions or credentials in deployment logs.
        raise SystemExit('Database initialization failed; check private database connection and schema.') from None
