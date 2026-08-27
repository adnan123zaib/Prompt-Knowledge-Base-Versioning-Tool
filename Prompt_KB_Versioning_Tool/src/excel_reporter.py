from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from database import get_test_results
from version_manager import get_version
from regression_checker import check_regressions
from diff_engine import generate_diff


BASE_DIR = Path(__file__).resolve().parent.parent

REPORTS_DIR = BASE_DIR / "reports"

REPORTS_DIR.mkdir(
    parents=True,
    exist_ok=True
)


def style_header(row):
    """
    Apply formatting to a header row.
    """

    header_fill = PatternFill(
        fill_type="solid",
        fgColor="1F4E78"
    )

    header_font = Font(
        bold=True,
        color="FFFFFF"
    )

    for cell in row:

        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center"
        )


def auto_adjust_columns(sheet):
    """
    Automatically adjust Excel column widths.
    """

    for column_cells in sheet.columns:

        max_length = 0

        column_letter = get_column_letter(
            column_cells[0].column
        )

        for cell in column_cells:

            if cell.value is not None:

                length = len(
                    str(cell.value)
                )

                if length > max_length:
                    max_length = length

        sheet.column_dimensions[
            column_letter
        ].width = min(
            max_length + 2,
            60
        )


def create_summary_sheet(
    workbook,
    item_name,
    baseline_version,
    new_version,
    results,
    regressions
):
    """
    Create Summary worksheet.
    """

    sheet = workbook.create_sheet(
        "Summary"
    )

    sheet["A1"] = "Prompt & KB Versioning Report"

    sheet["A1"].font = Font(
        bold=True,
        size=16
    )

    sheet["A3"] = "Prompt/KB Name"
    sheet["B3"] = item_name

    sheet["A4"] = "Baseline Version"
    sheet["B4"] = f"v{baseline_version}"

    sheet["A5"] = "New Version"
    sheet["B5"] = f"v{new_version}"

    total_tests = len(results)

    passed = sum(
        1
        for result in results
        if result[5] == "PASS"
    )

    failed = sum(
        1
        for result in results
        if result[5] == "FAIL"
    )

    regression_count = len(
        regressions
    )

    sheet["A7"] = "Total Tests"
    sheet["B7"] = total_tests

    sheet["A8"] = "Passed"
    sheet["B8"] = passed

    sheet["A9"] = "Failed"
    sheet["B9"] = failed

    sheet["A10"] = "Regressions"
    sheet["B10"] = regression_count

    if regression_count > 0:

        overall_status = "NEEDS REVIEW"

    elif failed > 0:

        overall_status = "FAILED"

    else:

        overall_status = "PASSED"

    sheet["A12"] = "Overall Status"
    sheet["B12"] = overall_status

    sheet["A14"] = "Regression Rule"

    sheet["B14"] = (
        "PASS in baseline → FAIL in new version "
        "= REGRESSION"
    )

    sheet["A3"].font = Font(bold=True)
    sheet["A4"].font = Font(bold=True)
    sheet["A5"].font = Font(bold=True)
    sheet["A7"].font = Font(bold=True)
    sheet["A8"].font = Font(bold=True)
    sheet["A9"].font = Font(bold=True)
    sheet["A10"].font = Font(bold=True)
    sheet["A12"].font = Font(bold=True)
    sheet["A14"].font = Font(bold=True)

    auto_adjust_columns(sheet)


def create_test_results_sheet(
    workbook,
    results
):
    """
    Create Test Results worksheet.
    """

    sheet = workbook.create_sheet(
        "Test Results"
    )

    headers = [
        "Test ID",
        "Test Name",
        "Input",
        "Expected",
        "Actual Output",
        "Status",
        "Executed At"
    ]

    sheet.append(headers)

    style_header(
        sheet[1]
    )

    for result in results:

        (
            test_id,
            test_name,
            input_text,
            expected_keyword,
            actual_output,
            status,
            created_at
        ) = result

        sheet.append([
            test_id,
            test_name,
            input_text,
            expected_keyword,
            actual_output,
            status,
            created_at
        ])

    for row in sheet.iter_rows(
        min_row=2
    ):

        status_cell = row[5]

        if status_cell.value == "PASS":

            status_cell.font = Font(
                bold=True,
                color="008000"
            )

        elif status_cell.value == "FAIL":

            status_cell.font = Font(
                bold=True,
                color="FF0000"
            )

    auto_adjust_columns(sheet)


def create_regressions_sheet(
    workbook,
    regressions
):
    """
    Create Regressions worksheet.
    """

    sheet = workbook.create_sheet(
        "Regressions"
    )

    headers = [
        "Test ID",
        "Test Name",
        "Baseline",
        "New Version",
        "Result"
    ]

    sheet.append(headers)

    style_header(sheet[1])

    if not regressions:

        sheet.append([
            "-",
            "No regressions detected",
            "-",
            "-",
            "SAFE"
        ])

    else:

        for regression in regressions:

            test_id = regression.get(
                "test_id",
                "-"
            )

            test_name = regression.get(
                "test_name",
                "-"
            )

            baseline = regression.get(
                "baseline",
                "PASS"
            )

            new_status = regression.get(
                "new",
                "FAIL"
            )

            result = regression.get(
                "result",
                "REGRESSION"
            )

            sheet.append([
                test_id,
                test_name,
                baseline,
                new_status,
                result
            ])

    for row in sheet.iter_rows(
        min_row=2
    ):

        result_cell = row[4]

        if result_cell.value == "REGRESSION":

            result_cell.font = Font(
                bold=True,
                color="FF0000"
            )

        elif result_cell.value == "SAFE":

            result_cell.font = Font(
                bold=True,
                color="008000"
            )

    auto_adjust_columns(sheet)


def create_diff_sheet(
    workbook,
    old_content,
    new_content,
    baseline_version,
    new_version
):
    """
    Create Version Diff worksheet.
    """

    sheet = workbook.create_sheet(
        "Version Diff"
    )

    sheet["A1"] = "Version Difference"

    sheet["A1"].font = Font(
        bold=True,
        size=16
    )

    sheet["A3"] = "Baseline Version"
    sheet["B3"] = f"v{baseline_version}"

    sheet["A4"] = "New Version"
    sheet["B4"] = f"v{new_version}"

    sheet["A6"] = "Change"
    sheet["B6"] = "Content"

    style_header(
        sheet[6]
    )

    diff = generate_diff(
        old_content,
        new_content
    )

    if not diff:

        sheet.append([
            "NO CHANGE",
            "No differences found."
        ])

    else:

        diff_lines = diff.splitlines()

        for line in diff_lines:

            if line.startswith("---"):
                change_type = "VERSION"

            elif line.startswith("+++"):
                change_type = "VERSION"

            elif line.startswith("+"):

                change_type = "ADDED"

            elif line.startswith("-"):

                change_type = "REMOVED"

            else:

                change_type = "CONTEXT"

            sheet.append([
                change_type,
                line
            ])

    for row in sheet.iter_rows(
        min_row=7
    ):

        change_cell = row[0]

        if change_cell.value == "ADDED":

            change_cell.font = Font(
                bold=True,
                color="008000"
            )

        elif change_cell.value == "REMOVED":

            change_cell.font = Font(
                bold=True,
                color="FF0000"
            )

    auto_adjust_columns(sheet)


def generate_excel_report(
    item_name,
    baseline_version,
    new_version
):
    """
    Generate complete Excel report.
    """

    print("\nGenerating Excel report...")

    baseline_data = get_version(
        item_name,
        baseline_version
    )

    new_data = get_version(
        item_name,
        new_version
    )

    if baseline_data is None:

        raise ValueError(
            "Baseline version not found."
        )

    if new_data is None:

        raise ValueError(
            "New version not found."
        )

    results = get_test_results(
        item_name,
        new_version
    )

    regressions = check_regressions(
        item_name,
        baseline_version,
        new_version
    )

    old_content = baseline_data[4]
    new_content = new_data[4]

    workbook = Workbook()

    # Remove default sheet
    default_sheet = workbook.active

    workbook.remove(
        default_sheet
    )

    # Create all required sheets
    create_summary_sheet(
        workbook,
        item_name,
        baseline_version,
        new_version,
        results,
        regressions
    )

    create_test_results_sheet(
        workbook,
        results
    )

    create_regressions_sheet(
        workbook,
        regressions
    )

    create_diff_sheet(
        workbook,
        old_content,
        new_content,
        baseline_version,
        new_version
    )

    # Report filename
    safe_name = item_name.replace(
        " ",
        "_"
    )

    filename = (
        f"{safe_name}_"
        f"v{baseline_version}_"
        f"to_v{new_version}_"
        f"report.xlsx"
    )

    report_path = (
        REPORTS_DIR / filename
    )

    workbook.save(
        report_path
    )

    print(
        f"\nExcel report created:"
    )

    print(report_path)

    return report_path