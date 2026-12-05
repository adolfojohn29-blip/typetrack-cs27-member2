# TypeTrack - CS-27
# Flask extensions module
# ELEC4 Python Case Study Project

import sqlite3

from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect

from sqlalchemy import event
from sqlalchemy.engine import Engine


# Database ORM
db = SQLAlchemy()

# Database migrations
migrate = Migrate()

# User authentication
login_manager = LoginManager()

# Protection against cross-site request forgery
csrf = CSRFProtect()


@event.listens_for(Engine, "connect")
def enable_sqlite_foreign_keys(
    dbapi_connection,
    connection_record
):
    """Enable foreign keys for every SQLite connection."""

    if not isinstance(dbapi_connection, sqlite3.Connection):
        return

    # Python 3.12+ exposes the autocommit attribute.
    previous = getattr(dbapi_connection, "autocommit", None)

    if previous is not None:
        dbapi_connection.autocommit = True

    cursor = dbapi_connection.cursor()

    try:
        cursor.execute("PRAGMA foreign_keys=ON")

    finally:
        cursor.close()

        if previous is not None:
            dbapi_connection.autocommit = previous