import sqlite3
from pathlib import Path
from typing import Literal

DATABASE_PATH = Path(__file__).with_name("submissions.db")

SubmissionSource = Literal["text", "file"]


def connect_database() -> sqlite3.Connection:
    connection = sqlite3.connect(
        DATABASE_PATH,
        timeout=30,
        check_same_thread=False,
    )
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout = 30000")
    return connection


def initialize_database() -> None:
    connection = connect_database()

    try:
        connection.execute("PRAGMA journal_mode = WAL")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source TEXT NOT NULL CHECK (source IN ('text', 'file')),
                original_filename TEXT,
                content TEXT NOT NULL,
                characters INTEGER NOT NULL,
                byte_size INTEGER NOT NULL,
                created_at TEXT NOT NULL
                    DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
            )
            """
        )
        connection.commit()
    finally:
        connection.close()


def insert_submission(
    *,
    source: SubmissionSource,
    original_filename: str | None,
    content: str,
    characters: int,
    byte_size: int,
) -> dict:
    connection = connect_database()

    try:
        with connection:
            cursor = connection.execute(
                """
                INSERT INTO submissions (
                    source,
                    original_filename,
                    content,
                    characters,
                    byte_size
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    source,
                    original_filename,
                    content,
                    characters,
                    byte_size,
                ),
            )

            submission_id = cursor.lastrowid

            if submission_id is None:
                raise sqlite3.IntegrityError(
                    "SQLite did not return an inserted row ID."
                )

        row = connection.execute(
            """
            SELECT
                id,
                source,
                original_filename,
                characters,
                byte_size,
                created_at
            FROM submissions
            WHERE id = ?
            """,
            (submission_id,),
        ).fetchone()

        if row is None:
            raise sqlite3.IntegrityError(
                "Inserted submission could not be read back."
            )

        return dict(row)
    finally:
        connection.close()