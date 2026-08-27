from database import (
    initialize_database,
    get_all_test_cases,
    save_test_result,
    insert_test_case,
    get_connection
)

from version_manager import get_version


def setup_default_tests():
    """
    Create the four Phase 2 tests.

    V1:
        TC001 PASS
        TC002 PASS
        TC003 PASS
        TC004 PASS

    V2:
        TC001 FAIL
        TC002 PASS
        TC003 PASS
        TC004 PASS
    """

    tests = [
        (
            "TC001",
            "Claim deadline",
            "What is the claim deadline?",
            "30 days"
        ),
        (
            "TC002",
            "Customer questions",
            "Does the prompt answer customer questions?",
            "customer questions"
        ),
        (
            "TC003",
            "Knowledge base",
            "Does the prompt use the company knowledge base?",
            "knowledge base"
        ),
        (
            "TC004",
            "Support policy",
            "Does the prompt contain the refund policy?",
            "refund"
        )
    ]

    connection = get_connection()
    cursor = connection.cursor()

    # Remove old test definitions
    cursor.execute("DELETE FROM test_cases")

    connection.commit()
    connection.close()

    # Insert exactly four tests
    for (
        test_id,
        test_name,
        input_text,
        expected_keyword
    ) in tests:

        insert_test_case(
            test_id,
            test_name,
            input_text,
            expected_keyword
        )


def run_test_suite(item_name, version_number):
    """
    Run four tests against a specific version.
    """

    initialize_database()

    setup_default_tests()

    version = get_version(
        item_name,
        version_number
    )

    if version is None:
        return []

    content = version[4] or ""
    content_lower = content.lower()

    test_cases = get_all_test_cases()

    results = []

    for (
        test_id,
        test_name,
        input_text,
        expected_keyword
    ) in test_cases:

        if expected_keyword.lower() in content_lower:
            status = "PASS"
        else:
            status = "FAIL"

        save_test_result(
            item_name,
            version_number,
            test_id,
            test_name,
            input_text,
            expected_keyword,
            content,
            status
        )

        results.append(
            {
                "test_id": test_id,
                "test_name": test_name,
                "status": status
            }
        )

    return results