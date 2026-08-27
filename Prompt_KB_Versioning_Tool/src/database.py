import sqlite3
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

DATABASE_PATH = BASE_DIR / "data" / "versioning.db"


def get_connection():
    """Create and return a database connection."""

    DATABASE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    connection = sqlite3.connect(
        DATABASE_PATH
    )

    return connection


def initialize_database():
    """Create all required database tables."""

    connection = get_connection()
    cursor = connection.cursor()

    # Version table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS versions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,
            item_type TEXT NOT NULL,
            version_number INTEGER NOT NULL,
            content TEXT NOT NULL,
            author TEXT NOT NULL,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(item_name, version_number)
        )
    """)

    # Test case table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS test_cases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            test_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            input_text TEXT NOT NULL,
            expected_keyword TEXT NOT NULL
        )
    """)

    # Test results table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS test_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,
            version_number INTEGER NOT NULL,
            test_id TEXT NOT NULL,
            test_name TEXT NOT NULL,
            input_text TEXT NOT NULL,
            expected_keyword TEXT NOT NULL,
            actual_output TEXT,
            status TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()
    connection.close()


def insert_test_case(
    test_id,
    name,
    input_text,
    expected_keyword
):
    """Insert a test case into the database."""

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT OR IGNORE INTO test_cases
        (
            test_id,
            name,
            input_text,
            expected_keyword
        )
        VALUES (?, ?, ?, ?)
    """, (
        test_id,
        name,
        input_text,
        expected_keyword
    ))

    connection.commit()
    connection.close()


def get_all_test_cases():
    """Return all stored test cases."""

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            test_id,
            name,
            input_text,
            expected_keyword
        FROM test_cases
        ORDER BY id
    """)

    tests = cursor.fetchall()

    connection.close()

    return tests


def save_test_result(
    item_name,
    version_number,
    test_id,
    test_name,
    input_text,
    expected_keyword,
    actual_output,
    status
):
    """Save a test execution result."""

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO test_results
        (
            item_name,
            version_number,
            test_id,
            test_name,
            input_text,
            expected_keyword,
            actual_output,
            status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        item_name,
        version_number,
        test_id,
        test_name,
        input_text,
        expected_keyword,
        actual_output,
        status
    ))

    connection.commit()
    connection.close()


def get_test_results(
    item_name,
    version_number
):
    """Get test results for a specific version."""

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            test_id,
            test_name,
            input_text,
            expected_keyword,
            actual_output,
            status,
            created_at
        FROM test_results
        WHERE item_name = ?
        AND version_number = ?
        ORDER BY id
    """, (
        item_name,
        version_number
    ))

    results = cursor.fetchall()

    connection.close()

    return results


if __name__ == "__main__":
    initialize_database()
    print("Database initialized successfully.")