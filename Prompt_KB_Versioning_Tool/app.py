
import os
import sqlite3
import difflib
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

# ============================================================
# PATHS
# ============================================================

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "data" / "versioning.db"
REPORTS_DIR = ROOT / "reports"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# DATABASE
# ============================================================

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS versions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,
            version_number INTEGER NOT NULL,
            item_type TEXT NOT NULL,
            author TEXT NOT NULL,
            description TEXT,
            content TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(item_name, version_number)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS test_cases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            test_id TEXT UNIQUE NOT NULL,
            test_name TEXT NOT NULL,
            input_text TEXT,
            expected_keyword TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS test_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,
            version_number INTEGER NOT NULL,
            test_id TEXT NOT NULL,
            test_name TEXT NOT NULL,
            input_text TEXT,
            expected_keyword TEXT,
            actual_content TEXT,
            status TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


def normalize_name(name):
    return " ".join(name.strip().split())


def get_items():
    conn = db()
    rows = conn.execute("""
        SELECT DISTINCT item_name
        FROM versions
        ORDER BY item_name COLLATE NOCASE
    """).fetchall()
    conn.close()
    return [r["item_name"] for r in rows]


def get_versions(item_name):
    conn = db()
    rows = conn.execute("""
        SELECT *
        FROM versions
        WHERE LOWER(TRIM(item_name)) = LOWER(TRIM(?))
        ORDER BY version_number
    """, (item_name,)).fetchall()
    conn.close()
    return rows


def get_version(item_name, version_number):
    conn = db()
    row = conn.execute("""
        SELECT *
        FROM versions
        WHERE LOWER(TRIM(item_name)) = LOWER(TRIM(?))
          AND version_number = ?
    """, (item_name, version_number)).fetchone()
    conn.close()
    return row


def create_version(item_name, item_type, author, description, content):
    item_name = normalize_name(item_name)
    conn = db()

    row = conn.execute("""
        SELECT COALESCE(MAX(version_number), 0) AS max_version
        FROM versions
        WHERE LOWER(TRIM(item_name)) = LOWER(TRIM(?))
    """, (item_name,)).fetchone()

    next_version = int(row["max_version"]) + 1

    conn.execute("""
        INSERT INTO versions
        (item_name, version_number, item_type, author, description, content)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        item_name,
        next_version,
        item_type,
        author,
        description,
        content
    ))

    conn.commit()
    conn.close()
    return next_version


# ============================================================
# TESTS
# ============================================================

def seed_default_tests():
    tests = [
        ("TC001", "Claim deadline", "What is the claim deadline?", "30 days"),
        ("TC002", "Customer questions", "Does the prompt answer customer questions?", "customer questions"),
        ("TC003", "Knowledge base", "Does the prompt use the company knowledge base?", "knowledge base"),
        ("TC004", "Support policy", "Does the prompt contain the refund policy?", "refund"),
    ]

    conn = db()
    for test_id, name, input_text, keyword in tests:
        conn.execute("""
            INSERT INTO test_cases
            (test_id, test_name, input_text, expected_keyword)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(test_id) DO UPDATE SET
                test_name = excluded.test_name,
                input_text = excluded.input_text,
                expected_keyword = excluded.expected_keyword
        """, (test_id, name, input_text, keyword))
    conn.commit()
    conn.close()


def get_tests():
    seed_default_tests()
    conn = db()
    rows = conn.execute("""
        SELECT test_id, test_name, input_text, expected_keyword
        FROM test_cases
        ORDER BY test_id
    """).fetchall()
    conn.close()
    return rows


def run_tests(item_name, version_number):
    version = get_version(item_name, version_number)
    if not version:
        return []

    content = (version["content"] or "").lower()
    tests = get_tests()
    results = []

    conn = db()

    for test in tests:
        passed = test["expected_keyword"].lower() in content
        status = "PASS" if passed else "FAIL"

        conn.execute("""
            DELETE FROM test_results
            WHERE LOWER(TRIM(item_name)) = LOWER(TRIM(?))
              AND version_number = ?
              AND test_id = ?
        """, (item_name, version_number, test["test_id"]))

        conn.execute("""
            INSERT INTO test_results
            (item_name, version_number, test_id, test_name,
             input_text, expected_keyword, actual_content, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            item_name,
            version_number,
            test["test_id"],
            test["test_name"],
            test["input_text"],
            test["expected_keyword"],
            version["content"] or "",
            status
        ))

        results.append({
            "test_id": test["test_id"],
            "test_name": test["test_name"],
            "status": status,
        })

    conn.commit()
    conn.close()
    return results


def get_test_results(item_name, version_number):
    conn = db()
    rows = conn.execute("""
        SELECT test_id, test_name, status
        FROM test_results
        WHERE LOWER(TRIM(item_name)) = LOWER(TRIM(?))
          AND version_number = ?
        ORDER BY test_id
    """, (item_name, version_number)).fetchall()
    conn.close()
    return rows


def regression_results(item_name, baseline, new):
    # Make sure both versions have current test results.
    run_tests(item_name, baseline)
    run_tests(item_name, new)

    old = {r["test_id"]: r for r in get_test_results(item_name, baseline)}
    new_rows = {r["test_id"]: r for r in get_test_results(item_name, new)}

    regressions = []

    for test_id, old_row in old.items():
        if test_id in new_rows:
            if old_row["status"] == "PASS" and new_rows[test_id]["status"] == "FAIL":
                regressions.append({
                    "test_id": test_id,
                    "test_name": new_rows[test_id]["test_name"],
                    "baseline": "PASS",
                    "new": "FAIL",
                })

    return regressions


# ============================================================
# EXCEL
# ============================================================

def export_report(item_name, baseline=None, new=None):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_name = "".join(c if c.isalnum() or c in "_-" else "_" for c in item_name)

    if baseline is not None and new is not None:
        filename = f"{safe_name}_v{baseline}_to_v{new}_{timestamp}.xlsx"
    else:
        filename = f"{safe_name}_report_{timestamp}.xlsx"

    path = REPORTS_DIR / filename

    wb = Workbook()
    ws = wb.active
    ws.title = "Summary"

    ws["A1"] = "Prompt & KB Versioning Report"
    ws["A1"].font = Font(bold=True, size=16)

    ws["A3"] = "Prompt/KB"
    ws["B3"] = item_name

    if baseline is not None and new is not None:
        ws["A4"] = "Baseline Version"
        ws["B4"] = baseline
        ws["A5"] = "New Version"
        ws["B5"] = new

        regressions = regression_results(item_name, baseline, new)

        ws["A7"] = "Regression Count"
        ws["B7"] = len(regressions)

        row = 9
        headers = ["Test ID", "Test Name", "Baseline", "New", "Status"]
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=row, column=col, value=header)
            cell.font = Font(bold=True)
            cell.fill = PatternFill("solid", fgColor="D9EAF7")

        for reg in regressions:
            row += 1
            values = [
                reg["test_id"],
                reg["test_name"],
                reg["baseline"],
                reg["new"],
                "REGRESSION"
            ]
            for col, value in enumerate(values, 1):
                ws.cell(row=row, column=col, value=value)

    else:
        rows = get_versions(item_name)
        ws["A4"] = "Version Count"
        ws["B4"] = len(rows)

        row = 6
        headers = ["Version", "Type", "Author", "Description", "Created At"]
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=row, column=col, value=header)
            cell.font = Font(bold=True)
            cell.fill = PatternFill("solid", fgColor="D9EAF7")

        for version in rows:
            row += 1
            values = [
                f"v{version['version_number']}",
                version["item_type"],
                version["author"],
                version["description"],
                version["created_at"],
            ]
            for col, value in enumerate(values, 1):
                ws.cell(row=row, column=col, value=value)

    for column in ws.columns:
        max_len = 0
        letter = column[0].column_letter
        for cell in column:
            value = "" if cell.value is None else str(cell.value)
            max_len = max(max_len, len(value))
        ws.column_dimensions[letter].width = min(max(max_len + 2, 12), 45)

    for row in ws.iter_rows():
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    wb.save(path)
    return path


# ============================================================
# UI STYLE
# ============================================================

st.set_page_config(
    page_title="Prompt & KB Versioning",
    page_icon="📘",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0f1b3d 0%, #172653 52%, #0d1734 100%);
        min-width: 275px;
        max-width: 275px;
    }

    [data-testid="stSidebar"] > div:first-child {
        padding-top: 1.1rem;
    }

    [data-testid="stSidebar"] [data-testid="stButton"] > button {
        width: 100%;
        min-height: 48px;
        border: 1px solid rgba(255,255,255,.12);
        border-radius: 12px;
        background: rgba(255,255,255,.07);
        color: #ffffff !important;
        font-weight: 650;
        text-align: left;
        padding: 0 16px;
        margin: 4px 0;
        transition: all .18s ease;
    }

    [data-testid="stSidebar"] [data-testid="stButton"] > button:hover {
        background: rgba(249,115,22,.18);
        border-color: #fb923c;
        transform: translateX(2px);
    }

    [data-testid="stSidebar"] [data-testid="stButton"] > button p {
        color: #ffffff !important;
        font-size: 14px;
    }

    .brand {
        background: linear-gradient(145deg, #1f3167, #172653);
        border: 1px solid rgba(255,255,255,.12);
        border-radius: 18px;
        padding: 20px 18px;
        margin-bottom: 18px;
        box-shadow: 0 12px 28px rgba(0,0,0,.18);
    }

    .active-nav {
        min-height: 48px;
        display: flex;
        align-items: center;
        gap: 10px;
        padding: 0 16px;
        margin: 4px 0;
        border-radius: 12px;
        background: linear-gradient(90deg, #f97316, #ea580c);
        border: 1px solid #fb923c;
        color: #ffffff;
        font-weight: 750;
        box-shadow: 0 8px 18px rgba(249,115,22,.25);
    }

    .brand-title {
        font-size: 19px;
        font-weight: 800;
        letter-spacing: .3px;
        color: #ffffff !important;
    }

    .brand-subtitle {
        font-size: 12px;
        opacity: .88;
        margin-top: 5px;
        color: #dbe5ff !important;
    }


    /* Sky-blue main application background */
    .stApp {
        background: linear-gradient(135deg, #e0f2fe 0%, #f0f9ff 48%, #dff3ff 100%);
    }

    .main .block-container {
        background: transparent;
    }

    /* Keep content cards bright and readable against the sky-blue background */
    .hero {
        background: linear-gradient(135deg, #f8fdff 0%, #ffffff 58%, #effaff 100%);
        box-shadow: 0 12px 35px rgba(14, 116, 144, .10);
    }

    .kpi {
        background: linear-gradient(145deg, #ffffff, #f5fbff);
        box-shadow: 0 8px 24px rgba(14, 116, 144, .08);
    }

    .version-card {
        background: #ffffff;
        box-shadow: 0 6px 18px rgba(14, 116, 144, .06);
    }

    .main .block-container {
        max-width: 1500px;
        padding-top: 2.2rem;
        padding-bottom: 3rem;
    }

    .hero {
        background: linear-gradient(135deg, #fff4e8 0%, #ffffff 58%, #fffaf5 100%);
        border: 1px solid #fed7aa;
        border-left: 6px solid #f97316;
        border-radius: 22px;
        padding: 25px 30px;
        margin-bottom: 24px;
        box-shadow: 0 12px 35px rgba(249, 115, 22, .10);
    }

    .hero-title {
        font-size: 34px;
        line-height: 1.15;
        font-weight: 850;
        letter-spacing: -0.6px;
        margin: 0;
        color: #9a3412;
    }

    .hero-subtitle {
        color: #64748b;
        margin-top: 5px;
    }

    .kpi {
        background: linear-gradient(145deg, #ffffff, #fffaf5);
        border: 1px solid #fed7aa;
        border-top: 4px solid #f97316;
        border-radius: 18px;
        padding: 20px;
        box-shadow: 0 8px 24px rgba(249,115,22,.08);
        min-height: 112px;
    }

    .kpi-label {
        color: #9a3412;
        font-size: 13px;
        font-weight: 650;
    }

    .kpi-value {
        font-size: 28px;
        font-weight: 850;
        margin-top: 5px;
        color: #c2410c;
    }

    .section-title {
        font-size: 20px;
        font-weight: 800;
        color: #9a3412;
        margin: 26px 0 12px;
        border-left: 4px solid #f97316;
        padding-left: 10px;
    }


    div.stButton > button[kind="primary"],
    div.stButton > button[data-testid="baseButton-primary"] {
        background: linear-gradient(90deg, #f97316, #ea580c) !important;
        border-color: #ea580c !important;
        color: white !important;
        font-weight: 750 !important;
        box-shadow: 0 8px 18px rgba(249,115,22,.20);
    }

    div.stButton > button[kind="primary"]:hover,
    div.stButton > button[data-testid="baseButton-primary"]:hover {
        background: linear-gradient(90deg, #ea580c, #c2410c) !important;
        border-color: #c2410c !important;
    }

    [data-testid="stDownloadButton"] button {
        border-color: #f97316 !important;
        color: #c2410c !important;
    }

    [data-testid="stDownloadButton"] button:hover {
        background: #fff7ed !important;
        border-color: #ea580c !important;
    }

    [data-testid="stSelectbox"] > div > div {
        border-color: #fed7aa !important;
        background: #f8fdff !important;
    }

    [data-testid="stDataFrame"] {
        border-radius: 14px;
        overflow: hidden;
        box-shadow: 0 5px 18px rgba(14, 116, 144, .06);
    }

    [data-testid="stSelectbox"] > div > div:focus-within {
        border-color: #f97316 !important;
        box-shadow: 0 0 0 1px #f97316 !important;
    }

    .success-box {
        background: #ecfdf5;
        border: 1px solid #a7f3d0;
        border-radius: 14px;
        padding: 18px;
    }

    .danger-box {
        background: #fff1f2;
        border: 1px solid #fecdd3;
        border-radius: 14px;
        padding: 18px;
    }

    .version-card {
        background: white;
        border: 1px solid #e5e7eb;
        border-radius: 14px;
        padding: 16px;
        margin-bottom: 12px;
    }
</style>
""", unsafe_allow_html=True)


# ============================================================
# APP
# ============================================================

init_db()
seed_default_tests()

if "page" not in st.session_state:
    st.session_state.page = "Dashboard"

with st.sidebar:
    st.markdown("""
    <div class="brand">
        <div class="brand-title">📊 INTERNAL<br>MANAGEMENT TOOL</div>
        <div class="brand-subtitle">Prompt &amp; Knowledge-Base Versioning</div>
    </div>
    """, unsafe_allow_html=True)

    pages = [
        ("📊", "Dashboard"),
        ("📁", "Versions"),
        ("✏️", "Create Version"),
        ("🔀", "Version Diff"),
        ("🧪", "Test Suite"),
        ("⚠️", "Regression Detection"),
        ("📄", "Excel Reports"),
    ]

    for icon, label in pages:
        active = st.session_state.page == label
        if active:
            st.markdown(
                f'<div class="active-nav"><span>{icon}</span><span>{label}</span></div>',
                unsafe_allow_html=True
            )
        else:
            if st.button(f"{icon}  {label}", key=f"nav_{label}", use_container_width=True):
                st.session_state.page = label
                st.rerun()

    st.markdown("---")
    st.caption("Track versions • test changes • detect regressions • export stakeholder reports")


# ============================================================
# DASHBOARD
# ============================================================

if st.session_state.page == "Dashboard":

    st.markdown("""
    <div class="hero">
        <div class="hero-title">Prompt & Knowledge-Base Versioning</div>
        <div class="hero-subtitle">
            Version control • Automated testing • Regression detection • Excel reporting
        </div>
    </div>
    """, unsafe_allow_html=True)

    items = get_items()

    if not items:
        st.info("No Prompt/KB versions yet. Open Create Version to add your first version.")
        st.stop()

    selected = st.selectbox("Select Prompt / Knowledge Base", items)

    versions = get_versions(selected)
    # Dashboard counts test executions across all versions.
    # With v1 + v2 and 4 test cases per version, this correctly shows 8.
    total_tests = 0
    total_pass = 0
    total_fail = 0
    total_regressions = 0

    for v in versions:
        results = get_test_results(selected, v["version_number"])

        # If a version has not been run yet, it is still counted as 4 planned tests.
        total_tests += len(get_tests()) if not results else len(results)
        total_pass += sum(r["status"] == "PASS" for r in results)
        total_fail += sum(r["status"] == "FAIL" for r in results)

    if len(versions) >= 2:
        regs = regression_results(
            selected,
            versions[-2]["version_number"],
            versions[-1]["version_number"]
        )
        total_regressions = len(regs)

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.markdown(f'<div class="kpi"><div class="kpi-label">Current Version</div><div class="kpi-value">v{versions[-1]["version_number"]}</div></div>', unsafe_allow_html=True)

    with c2:
        st.markdown(f'<div class="kpi"><div class="kpi-label">Total Test Runs</div><div class="kpi-value">{total_tests}</div></div>', unsafe_allow_html=True)

    with c3:
        st.markdown(f'<div class="kpi"><div class="kpi-label">Passed / Failed</div><div class="kpi-value">{total_pass} / {total_fail}</div></div>', unsafe_allow_html=True)

    with c4:
        st.markdown(f'<div class="kpi"><div class="kpi-label">Regressions</div><div class="kpi-value">{total_regressions}</div></div>', unsafe_allow_html=True)

    st.markdown('<div class="section-title">Recent Versions</div>', unsafe_allow_html=True)

    data = []
    for v in reversed(versions[-5:]):
        data.append({
            "Version": f"v{v['version_number']}",
            "Type": v["item_type"],
            "Author": v["author"],
            "Description": v["description"],
            "Created": v["created_at"],
        })

    st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)


# ============================================================
# VERSIONS
# ============================================================

elif st.session_state.page == "Versions":

    st.markdown('<div class="hero-title">Version History</div>', unsafe_allow_html=True)

    items = get_items()
    if not items:
        st.info("No versions found.")
        st.stop()

    selected = st.selectbox("Prompt / Knowledge Base", items)
    versions = get_versions(selected)

    for v in versions:
        st.markdown(f"""
        <div class="version-card">
            <b>v{v["version_number"]} | {v["item_type"]}</b><br>
            Author: {v["author"]}<br>
            Description: {v["description"] or ""}
        </div>
        """, unsafe_allow_html=True)

        with st.expander(f"View v{v['version_number']} content"):
            st.code(v["content"] or "", language="text")


# ============================================================
# CREATE VERSION
# ============================================================

elif st.session_state.page == "Create Version":

    st.markdown('<div class="hero-title">Create New Version</div>', unsafe_allow_html=True)

    with st.form("create_version_form"):
        item_name = st.text_input("Prompt / KB name")
        item_type = st.selectbox("Type", ["prompt", "kb"])
        author = st.text_input("Author")
        description = st.text_input("Description")
        content = st.text_area("Content", height=260)

        submitted = st.form_submit_button("Create Version", type="primary")

    if submitted:
        if not all([item_name.strip(), author.strip(), description.strip(), content.strip()]):
            st.error("Please complete all fields.")
        else:
            v = create_version(
                item_name,
                item_type,
                author,
                description,
                content
            )
            st.success(f"Version v{v} created successfully!")


# ============================================================
# DIFF
# ============================================================

elif st.session_state.page == "Version Diff":

    st.markdown('<div class="hero-title">Version Diff</div>', unsafe_allow_html=True)

    items = get_items()

    if not items:
        st.info("No versions available.")
        st.stop()

    selected = st.selectbox("Prompt / Knowledge Base", items)
    versions = get_versions(selected)
    numbers = [v["version_number"] for v in versions]

    if len(numbers) < 2:
        st.info("Create at least two versions to compare them.")
        st.stop()

    c1, c2 = st.columns(2)

    with c1:
        old_v = st.selectbox("Old Version", numbers, index=0)

    with c2:
        new_v = st.selectbox("New Version", numbers, index=min(1, len(numbers)-1))

    if st.button("Compare Versions", type="primary"):
        old = get_version(selected, old_v)
        new = get_version(selected, new_v)

        diff = difflib.unified_diff(
            (old["content"] or "").splitlines(),
            (new["content"] or "").splitlines(),
            fromfile="Old Version",
            tofile="New Version",
            lineterm=""
        )

        diff_text = "\n".join(diff)

        if diff_text:
            st.code(diff_text, language="diff")
        else:
            st.success("No differences found.")


# ============================================================
# TEST SUITE
# ============================================================

elif st.session_state.page == "Test Suite":

    st.markdown('<div class="hero-title">Run Test Suite</div>', unsafe_allow_html=True)

    items = get_items()

    if not items:
        st.info("No versions available.")
        st.stop()

    selected = st.selectbox("Prompt / Knowledge Base", items)
    versions = get_versions(selected)
    numbers = [v["version_number"] for v in versions]

    version_number = st.selectbox("Version number", numbers)

    if st.button("Run 4 Tests", type="primary"):
        results = run_tests(selected, version_number)

        st.markdown(f"### Running 4 tests for {selected} v{version_number}...")

        for result in results:
            if result["status"] == "PASS":
                st.success(f'{result["test_id"]} → PASS')
            else:
                st.error(f'{result["test_id"]} → FAIL')

        passed = sum(r["status"] == "PASS" for r in results)
        failed = sum(r["status"] == "FAIL" for r in results)

        st.markdown("### Test Summary")

        a, b, c = st.columns(3)
        a.metric("Total Tests", len(results))
        b.metric("Passed", passed)
        c.metric("Failed", failed)


# ============================================================
# REGRESSION
# ============================================================

elif st.session_state.page == "Regression Detection":

    st.markdown('<div class="hero-title">Regression Detection</div>', unsafe_allow_html=True)

    items = get_items()

    if not items:
        st.info("No versions available.")
        st.stop()

    selected = st.selectbox("Prompt / Knowledge Base", items)
    versions = get_versions(selected)
    numbers = [v["version_number"] for v in versions]

    if len(numbers) < 2:
        st.info("Create at least two versions to compare.")
        st.stop()

    c1, c2 = st.columns(2)

    with c1:
        baseline = st.selectbox("Baseline Version", numbers, index=0)

    with c2:
        new = st.selectbox("New Version", numbers, index=1)

    if st.button("Check Regressions", type="primary"):

        regressions = regression_results(
            selected,
            baseline,
            new
        )

        if not regressions:
            st.success("No regressions detected.")
        else:
            st.error(f"{len(regressions)} regression(s) detected!")

            for reg in regressions:
                st.markdown(f"""
                **{reg["test_id"]} - {reg["test_name"]}**

                Baseline: **{reg["baseline"]}**  
                New: **{reg["new"]}

                **Status: REGRESSION**
                """)

            st.markdown("---")

            path = export_report(
                selected,
                baseline,
                new
            )

            with open(path, "rb") as f:
                st.download_button(
                    "Download Regression Excel Report",
                    data=f,
                    file_name=path.name,
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )


# ============================================================
# EXCEL REPORTS
# ============================================================

elif st.session_state.page == "Excel Reports":

    st.markdown('<div class="hero-title">Excel Reports</div>', unsafe_allow_html=True)

    items = get_items()

    if not items:
        st.info("No Prompt/KB versions available.")
        st.stop()

    selected = st.selectbox("Prompt / Knowledge Base", items)

    if st.button("Generate Excel Report", type="primary"):

        path = export_report(selected)

        with open(path, "rb") as f:
            data = f.read()

        st.success(f"Report generated: {path.name}")

        st.download_button(
            "Download Excel Report",
            data=data,
            file_name=path.name,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    files = sorted(
        REPORTS_DIR.glob("*.xlsx"),
        key=lambda p: p.stat().st_mtime,
        reverse=True
    )

    st.markdown("### Existing Reports")

    if not files:
        st.info("No reports generated yet.")
    else:
        for file in files:
            with open(file, "rb") as f:
                st.download_button(
                    f"📄 {file.name}",
                    data=f,
                    file_name=file.name,
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key=f"download_{file.name}"
                )
