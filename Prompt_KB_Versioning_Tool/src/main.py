from excel_reporter import generate_excel_report
from test_runner import run_test_suite
from regression_checker import check_regressions
from database import initialize_database
from version_manager import (
    create_version,
    get_versions,
    get_version
)
from diff_engine import generate_diff


def create_new_version():
    print("\n--- Create New Version ---")

    item_name = input("Prompt/KB name: ").strip()
    item_type = input("Type (prompt/kb): ").strip().lower()
    author = input("Author: ").strip()
    description = input("Description: ").strip()

    print("\nEnter content.")
    print("Type END on a new line when finished.\n")

    content_lines = []

    while True:
        line = input()

        if line == "END":
            break

        content_lines.append(line)

    content = "\n".join(content_lines)

    if not content.strip():
        print("Content cannot be empty.")
        return

    version_number = create_version(
        item_name=item_name,
        item_type=item_type,
        content=content,
        author=author,
        description=description
    )

    print(f"\nVersion v{version_number} created successfully!")


def show_versions():
    print("\n--- Version History ---")

    item_name = input("Prompt/KB name: ").strip()

    versions = get_versions(item_name)

    if not versions:
        print("No versions found.")
        return

    for version in versions:
        (
            record_id,
            name,
            item_type,
            version_number,
            author,
            description,
            created_at
        ) = version

        print(
            f"\nv{version_number} | "
            f"{item_type} | "
            f"Author: {author}"
        )

        print(f"Description: {description}")
        print(f"Created: {created_at}")


def show_diff():
    print("\n--- Version Diff ---")

    item_name = input("Prompt/KB name: ").strip()

    try:
        old_version = int(
            input("Old version number: ").strip()
        )

        new_version = int(
            input("New version number: ").strip()
        )
    except ValueError:
        print("Version number must be a number.")
        return

    old_data = get_version(
        item_name,
        old_version
    )

    new_data = get_version(
        item_name,
        new_version
    )

    if old_data is None:
        print("Old version not found.")
        return

    if new_data is None:
        print("New version not found.")
        return

    old_content = old_data[4]
    new_content = new_data[4]

    diff = generate_diff(
        old_content,
        new_content
    )

    print("\n--- DIFFERENCE ---")

    if diff:
        print(diff)
    else:
        print("No changes found.")


def run_tests():
    print("\n--- Run Test Suite ---")

    item_name = input("Prompt/KB name: ").strip()

    try:
        version_number = int(
            input("Version number: ").strip()
        )
    except ValueError:
        print("Version number must be a number.")
        return

    # Make sure the requested version exists
    version = get_version(
        item_name,
        version_number
    )

    if version is None:
        print(
            f"Version v{version_number} "
            f"not found for {item_name}."
        )
        return

    print(
        f"\nRunning 4 tests for "
        f"{item_name} v{version_number}..."
    )

    results = run_test_suite(
        item_name,
        version_number
    )

    for result in results:
        print(
            f"{result['test_id']} → "
            f"{result['status']}"
        )

    print("\n--- Test Summary ---")

    total = len(results)

    passed = sum(
        1
        for result in results
        if result["status"] == "PASS"
    )

    failed = total - passed

    print(f"\nTotal Tests : {total}")
    print(f"Passed      : {passed}")
    print(f"Failed      : {failed}")


def check_version_regression():
    print("\n--- Regression Detection ---")

    item_name = input("Prompt/KB name: ").strip()

    try:
        baseline_version = int(
            input("Baseline version: ").strip()
        )

        new_version = int(
            input("New version: ").strip()
        )

    except ValueError:
        print("Version number must be a number.")
        return

    regressions = check_regressions(
        item_name,
        baseline_version,
        new_version
    )

    if not regressions:
        print("\nNo regressions detected.")
        return

    print(
        f"\n{len(regressions)} regression(s) detected!"
    )

    for regression in regressions:

        print(
            f"\n{regression['test_id']} - "
            f"{regression['test_name']}"
        )

        print()

        print(
            f"Baseline: "
            f"{regression['baseline']}"
        )

        print(
            f"New: "
            f"{regression['new']}"
        )

        print()

        print("Status: REGRESSION")


def export_excel_report():
    print("\n--- Excel Report ---")

    item_name = input(
        "Prompt/KB name: "
    ).strip()

    try:
        baseline_version = int(
            input("Baseline version: ").strip()
        )

        new_version = int(
            input("New version: ").strip()
        )
    except ValueError:
        print("Version number must be a number.")
        return

    try:
        report_path = generate_excel_report(
            item_name,
            baseline_version,
            new_version
        )

        print(
            "\nReport successfully generated."
        )

        print(
            f"Location: {report_path}"
        )

    except ValueError as error:
        print(
            f"\nError: {error}"
        )


def main():

    initialize_database()

    while True:

        print("\n==============================")
        print(" Prompt & KB Versioning Tool")
        print("==============================")

        print("1. Create New Version")
        print("2. View Version History")
        print("3. Compare Versions")
        print("4. Run Test Suite")
        print("5. Check Regressions")
        print("6. Export Excel Report")
        print("7. Exit")

        choice = input("\nSelect option: ").strip()

        if choice == "1":
            create_new_version()

        elif choice == "2":
            show_versions()

        elif choice == "3":
            show_diff()

        elif choice == "4":
            run_tests()

        elif choice == "5":
            check_version_regression()

        elif choice == "6":
            export_excel_report() # pyright: ignore[reportUndefinedVariable]

        elif choice == "7":
            print("Goodbye!")
            break

        else:
            print("Invalid option.")


if __name__ == "__main__":
    main()