##Prompt & Knowledge-Base Versioning Tool
[screen-capture (1).webm](https://github.com/user-attachments/assets/1141bcb0-a56f-483b-a3e9-37f3722e3fe4)

A Streamlit-based internal management tool for versioning prompts and knowledge bases, running automated tests, detecting regressions, and exporting Excel reports.

Features

Create and store prompt / knowledge-base versions

Maintain version history in SQLite

Compare two versions and display differences

Run automated test suites

Detect regressions between baseline and new versions

Export test and regression results to Excel

Monitor project health from a Streamlit dashboard

Workflow

Create / Update Prompt or KB
          ↓
      Save Version
          ↓
   Version Repository
          ↓
     Select Versions
          ↓
     View Version Diff
          ↓
      Run Test Suite
          ↓
  Detect Regressions
          ↓
     Excel Reporting

Technology

Python

Streamlit

SQLite

Pandas

OpenPyXL

HTML/CSS

Project Structure

Prompt_KB_Versioning_Tool/
├── app.py
├── src/
│   ├── main.py
│   ├── database.py
│   ├── version_manager.py
│   ├── test_runner.py
│   └── regression_checker.py
├── data/
│   └── versioning.db
├── reports/
└── requirements.txt

Installation

Open PowerShell in the project root:

cd "C:\Users\MughalComp\Downloads\Prompt_KB_Versioning_Tool"

Create a virtual environment:

python -m venv .venv

Activate it:

.\.venv\Scripts\Activate.ps1

If PowerShell blocks activation:

Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1

Install dependencies:

python -m pip install -r requirements.txt

Run CLI

cd src
python main.py

Menu:

1. Create New Version
2. View Version History
3. Compare Versions
4. Run Test Suite
5. Check Regressions
6. Export Excel Report
7. Exit

Run Dashboard

From the project root:

cd ..
python -m streamlit run app.py

Using python -m streamlit avoids the common PowerShell error where streamlit is not recognized.

Demonstration

Customer Support v1:

TC001 → PASS
TC002 → PASS
TC003 → PASS
TC004 → PASS

Total Tests : 4
Passed      : 4
Failed      : 0

Customer Support v2 intentionally introduces a regression:

TC001 → FAIL
TC002 → PASS
TC003 → PASS
TC004 → PASS

Total Tests : 4
Passed      : 3
Failed      : 1

Regression detection:

1 regression(s) detected!

TC001 - Claim deadline

Baseline: PASS
New: FAIL

Status: REGRESSION

Dashboard demonstration metrics:

Current Version     v2
Total Test Runs     8
Passed / Failed     7 / 1
Regressions         1

UI

The current interface uses a dark navy sidebar, sky-blue main background, orange accents, white cards, icon + page-name navigation, KPI cards, version tables, testing pages, regression detection, and Excel reporting.

Database

Existing project data is stored in:

data/versioning.db

Do not delete this file unless you intentionally want to reset the application's stored data.

Future Improvements

Authentication and role-based access

Prompt approval workflow

Search and filtering

Test-case management UI

Version tags

Detailed analytics

API integration

Cloud database support

Deployment

Goal

The project demonstrates an end-to-end approach for safely managing AI prompt and knowledge-base changes through versioning, automated validation, regression detection, and stakeholder reporting.
