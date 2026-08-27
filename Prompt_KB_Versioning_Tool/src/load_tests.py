from database import (
    initialize_database,
    insert_test_case
)

from pathlib import Path
import sys


BASE_DIR = Path(__file__).resolve().parent.parent

sys.path.append(
    str(BASE_DIR / "tests")
)

from sample_tests import SAMPLE_TESTS # pyright: ignore[reportMissingImports]


def load_sample_tests():

    initialize_database()

    for test in SAMPLE_TESTS:

        insert_test_case(
            test_id=test["test_id"],
            name=test["name"],
            input_text=test["input_text"],
            expected_keyword=test["expected_keyword"]
        )

    print(
        f"{len(SAMPLE_TESTS)} test cases loaded successfully."
    )


if __name__ == "__main__":
    load_sample_tests()