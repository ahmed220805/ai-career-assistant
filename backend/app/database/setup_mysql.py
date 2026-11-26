"""Create the application database and a least-privilege MySQL user.

Run once after initializing MySQL. Credentials come from the environment so no
password is stored in source control:

    MYSQL_ROOT_PASSWORD=... MYSQL_APP_PASSWORD=... python -m app.database.setup_mysql
"""
from __future__ import annotations

import os
import re

import pymysql
from pymysql.converters import escape_string

DB_NAME = "ai_career_assistant"
APP_USER = os.getenv("MYSQL_APP_USER", "career_app")
APP_PASSWORD = os.getenv("MYSQL_APP_PASSWORD", "")
ROOT_PASSWORD = os.getenv("MYSQL_ROOT_PASSWORD", "")
ROOT_USER = os.getenv("MYSQL_ROOT_USER", "root")
MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))

if not re.fullmatch(r"[A-Za-z0-9_]+", APP_USER):
    raise SystemExit("MYSQL_APP_USER may contain only letters, numbers and underscores")

_SQL_USER = escape_string(APP_USER)
_SQL_PASSWORD = escape_string(APP_PASSWORD)


def main() -> None:
    root = pymysql.connect(
        host=MYSQL_HOST, port=MYSQL_PORT, user=ROOT_USER,
        password=ROOT_PASSWORD, charset="utf8mb4",
    )
    try:
        with root.cursor() as cur:
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
            for host in ("localhost", "127.0.0.1"):
                cur.execute(
                    f"CREATE USER IF NOT EXISTS '{_SQL_USER}'@'{host}' "
                    f"IDENTIFIED BY '{_SQL_PASSWORD}'"
                )
                cur.execute(
                    f"GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, DROP, "
                    f"INDEX, REFERENCES ON `{DB_NAME}`.* TO '{_SQL_USER}'@'{host}'"
                )
            cur.execute("FLUSH PRIVILEGES")
        root.commit()
        print(f"Database '{DB_NAME}' and user '{APP_USER}' are ready.")
    finally:
        root.close()


if __name__ == "__main__":
    main()
