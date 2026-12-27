# ClearLedger — Finance Reconciliation Platform

A working portfolio application demonstrating finance operations, rule-based matching, data integrity, exception triage, and auditability. All records are synthetic; no employer, patient, or real financial data is included.

## Run locally
Python 3.12 recommended.
```bash
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000. Interactive API docs: http://127.0.0.1:8000/docs.

## Business problem
Finance teams need to compare expected invoice value with received payments, prioritize mismatches, document investigation, and provide traceable records. ClearLedger demonstrates a compact workflow using 180 synthetic invoices and five unmatched payment groups.

## Features
- Exact reference/currency matching, including split payments.
- Classification: matched, underpaid, overpaid, unpaid, unmatched.
- Integer cents for reliable money calculations; duplicate identifiers rejected.
- Dashboard, filters, CSV export, exception review and persistent audit history.
- API schemas, automated unit and integration tests, and GitHub Actions workflow.

## Design
```mermaid
flowchart LR
    A[Synthetic invoices and payments] --> B[Deterministic matching engine]
    B --> C[(SQLite)]
    C --> D[FastAPI]
    D --> E[Browser dashboard and CSV]
    E --> F[Exception review]
    F --> C
```
Reviews change workflow state only, not monetary values. Absolute open variance is an operational exposure metric, not a financial loss estimate. Currency is isolated in the engine; the demo dashboard handles USD only.

## Testing
```bash
python -m unittest discover -s tests -v
```
Tests include split payments, multi-currency isolation, duplicate rejection, invalid payments, classification, review and audit trail.

## Roadmap and limitations
This is a locally runnable demonstration, not production finance software. It lacks authentication, authorization, external ingestion, ERP connections and maker-checker approvals. The current matching engine is deterministic, not AI. Planned extensions: validated CSV imports, fuzzy matching with explicit human approval, a read-only AI explanation layer with evaluation, RBAC, Postgres and monitoring. Never use real financial or patient information in this demo.

## Portfolio
Demonstrates finance automation, Python, SQL, API development, data quality, and operational controls. Actual savings or accuracy improvements have not been claimed; synthetic tests are not evidence of production impact.
