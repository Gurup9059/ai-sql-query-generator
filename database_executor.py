
import sqlite3
import time
from pathlib import Path


DATABASE_NAME = "company.db"
MAX_ROWS = 500
QUERY_TIMEOUT_SECONDS = 5


def execute_sql(sql):
    """
    Execute SQL safely using:
    - SQLite read-only mode
    - Query-only protection
    - 5-second execution timeout
    - Maximum 500 result rows
    """

    db_path = Path(DATABASE_NAME).resolve()

    if not db_path.exists():
        raise RuntimeError("Database file not found.")

    database_uri = f"{db_path.as_uri()}?mode=ro"

    connection = sqlite3.connect(
        database_uri,
        uri=True
    )

    try:
        connection.execute("PRAGMA query_only = ON")

        deadline = time.monotonic() + QUERY_TIMEOUT_SECONDS

        connection.set_progress_handler(
            lambda: int(time.monotonic() > deadline),
            1000
        )

        cursor = connection.cursor()
        cursor.execute(sql)

        if cursor.description is None:
            raise RuntimeError(
                "Only SELECT queries are allowed."
            )

        column_names = [
            description[0]
            for description in cursor.description
        ]

        results = cursor.fetchmany(MAX_ROWS + 1)

        if len(results) > MAX_ROWS:
            raise RuntimeError(
                f"Query result exceeds the maximum limit of {MAX_ROWS} rows."
            )

        return column_names, results

    except sqlite3.Error as e:
        raise RuntimeError(
            f"Database error: {str(e)}"
        )

    finally:
        connection.close()
