"""One-shot additive migration. Never run broader initialization or print credentials."""
import os
from pathlib import Path
from db import get_connection, get_mysql_setting, mysql
from init_database import EXPECTED_TABLES, verified_schema_statements

TABLE = 'destination_price_reports'

def migration_statement():
    statement = (Path(__file__).resolve().parent / 'database/migrations/005_price_reports.sql').read_text().strip().rstrip(';')
    if statement not in verified_schema_statements() or not statement.startswith(f'CREATE TABLE IF NOT EXISTS {TABLE} ('):
        raise RuntimeError('Unexpected migration statement.')
    return statement

def tables(connection, database):
    with connection.cursor() as cursor:
        cursor.execute('SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s', (database,))
        return {row[0] for row in cursor.fetchall()}

def migrate():
    database = get_mysql_setting('MYSQL_DATABASE')
    if mysql is None or not database or not os.getenv('DB_BOOTSTRAP_ROOT_PASSWORD') or get_mysql_setting('MYSQL_USER') != 'sacredmiles_app':
        raise RuntimeError('Migration configuration is incomplete.')
    statement = migration_statement()
    root = mysql.connect(host=get_mysql_setting('MYSQL_HOST'), port=int(get_mysql_setting('MYSQL_PORT','3306')), database=database,user='root',password=os.environ['DB_BOOTSTRAP_ROOT_PASSWORD'], connection_timeout=5)
    try:
        before = tables(root, database)
        if not EXPECTED_TABLES - {TABLE} <= before or before - EXPECTED_TABLES:
            raise RuntimeError('Unexpected existing schema; migration stopped.')
        with root.cursor() as cursor:
            cursor.execute(statement)
        root.commit()
        if tables(root,database) != EXPECTED_TABLES:
            raise RuntimeError('Migration schema verification failed.')
    finally:
        root.close()
    with get_connection() as connection:
        if tables(connection,database) != EXPECTED_TABLES:
            raise RuntimeError('Runtime schema access verification failed.')
    print('SacredMiles additive migration verified: 13 tables, existing tables preserved.', flush=True)

if __name__ == '__main__':
    try:
        migrate()
    except Exception:
        raise SystemExit('Additive price report migration failed; inspect private configuration.') from None
