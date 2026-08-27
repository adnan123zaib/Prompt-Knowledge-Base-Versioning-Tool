from database import get_connection


def normalize_name(item_name):
    """Normalize Prompt/KB names for consistent searching."""
    return item_name.strip().lower()


def get_next_version(item_name):
    """
    Find the next version number for a prompt or KB item.
    """

    normalized_name = normalize_name(item_name)

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT MAX(version_number)
        FROM versions
        WHERE LOWER(TRIM(item_name)) = ?
        """,
        (normalized_name,)
    )

    result = cursor.fetchone()

    connection.close()

    if result[0] is None:
        return 1

    return result[0] + 1


def create_version(
    item_name,
    item_type,
    content,
    author,
    description=""
):
    """
    Create and save a new version.
    """

    item_name = item_name.strip()
    item_type = item_type.strip().lower()
    author = author.strip()
    description = description.strip()

    version_number = get_next_version(item_name)

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        INSERT INTO versions
        (
            item_name,
            item_type,
            version_number,
            content,
            author,
            description
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            item_name,
            item_type,
            version_number,
            content,
            author,
            description
        )
    )

    connection.commit()
    connection.close()

    return version_number


def get_versions(item_name):
    """
    Return all versions of a specific prompt or KB item.
    """

    normalized_name = normalize_name(item_name)

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT
            id,
            item_name,
            item_type,
            version_number,
            author,
            description,
            created_at
        FROM versions
        WHERE LOWER(TRIM(item_name)) = ?
        ORDER BY version_number ASC
        """,
        (normalized_name,)
    )

    versions = cursor.fetchall()

    connection.close()

    return versions


def get_version(item_name, version_number):
    """
    Retrieve the complete content of a specific version.
    """

    normalized_name = normalize_name(item_name)

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT
            id,
            item_name,
            item_type,
            version_number,
            content,
            author,
            description,
            created_at
        FROM versions
        WHERE LOWER(TRIM(item_name)) = ?
        AND version_number = ?
        """,
        (
            normalized_name,
            version_number
        )
    )

    version = cursor.fetchone()

    connection.close()

    return version