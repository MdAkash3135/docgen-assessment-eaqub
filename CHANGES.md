# CHANGES — Bug Fixes and Extensions

## Part 2: Bug Fixes

### Bug 1: Server does not start
- **Where:** `app/services.py`, line 7 (import statement)
- **Root cause:** The import was `from docx_tpl import DocxTemplate` but the actual package name is `docxtpl` (no underscore before "tpl").
- **Fix:** Changed import to `from docxtpl import DocxTemplate`.

### Bug 2: Total on the document is too small
- **Where:** `app/utils.py`, `calculate_total()` function
- **Root cause:** The loop used `range(len(items) - 1)` which iterates from index 0 to len-2, skipping the last item entirely.
- **Fix:** Changed to iterate all items directly with `for item in items`. Added `round(total, 2)` to avoid floating-point precision errors with money (e.g. `0.1 + 0.2` producing `0.30000000000000004`).

### Bug 3: Amounts lose their paisa (decimals)
- **Where:** `app/utils.py`, `format_amount()` function
- **Root cause:** The function used `int(amount)` before formatting, which truncated all decimal places. So `2500.50` was displayed as `2,500`.
- **Fix:** Changed format string from `f"{int(amount):,}"` to `f"{amount:,.2f}"` which always shows two decimal places.

### Bug 4: Date on the document is wrong
- **Where:** `app/utils.py`, `format_date()` function
- **Root cause:** The strftime format used `%M` (minutes) instead of `%m` (month). Since a date-only value has 0 minutes, the month always showed as `00`.
- **Fix:** Changed `%d/%M/%Y` to `%d/%m/%Y`.

### Bug 5: Request without address crashes the server
- **Where:** `app/services.py`, `build_context()` function
- **Root cause:** The code called `data["address"].strip()` unconditionally, but `address` is an optional field that can be `None`. Calling `.strip()` on `None` raises `AttributeError`.
- **Fix:** Added a guard: `data["address"].strip() if data.get("address") else ""`.

### Bug 6: Applicant name and file path are mixed up in /documents
- **Where:** `app/db.py`, `save_document()` function
- **Root cause:** The INSERT parameters were passed as `(file_path, applicant_name, ...)` but the SQL columns expect `(applicant_name, file_path, ...)`. The values were swapped.
- **Fix:** Corrected the parameter order to `(applicant_name, file_path, ...)`.

### Bug 7: Second Bangla-named applicant overwrites the first document
- **Where:** `app/utils.py`, `safe_filename()` function
- **Root cause:** The regex `[^A-Za-z0-9]+` stripped all non-ASCII characters. For Bangla names, the entire name was stripped, leaving an empty string. All Bangla-named applicants got the same filename (`.docx` or `_.docx`), overwriting each other.
- **Fix:** Added a fallback name `"document"` when the sanitised name is empty, and appended a unique 8-character UUID suffix to every filename to guarantee uniqueness.

### Bug 8: Amount column is empty in the Word file
- **Where:** `templates/application_template.docx`
- **Root cause:** The Word template used the variable `item.amount_dispaly` (a typo — "dispaly" instead of "display"), but `build_context()` provides `item.amount_display`. The names never matched, so the column was always empty.
- **Fix:** Corrected the typo in the template to `item.amount_display`.

### Unreported Bug: Mutable default argument causes data leaks between requests
- **Where:** `app/services.py`, `build_context()` function signature
- **Root cause:** The function used `def build_context(data, context={})`. In Python, mutable default arguments are shared across all calls. This meant data from one request (name, remarks, items) could leak into the next request's document — a serious data integrity bug.
- **Fix:** Removed the default parameter. The function now creates a fresh `context = {}` dict inside the function body on every call.

### Unreported Bug: Stale remarks appear on wrong documents
- **Where:** `app/services.py`, `build_context()` function
- **Root cause:** Remarks were only set when present (`if data.get("remarks"): context["remarks"] = ...`) but never cleared. Combined with the mutable default dict, a previous applicant's remarks would persist into the next applicant's context.
- **Fix:** Always set remarks: `context["remarks"] = data.get("remarks", "")`.

### Unreported Bug: SQL injection in search_documents
- **Where:** `app/db.py`, `search_documents()` function
- **Root cause:** The function built SQL using an f-string: `f"...WHERE applicant_name LIKE '%{name}%'..."`. This allows an attacker to inject arbitrary SQL through the `name` query parameter (e.g. `' OR 1=1; DROP TABLE documents; --`).
- **Fix:** Changed to a parameterised query using `?` placeholders.

### Data quality issue in legacy_documents.db
- The legacy database contains records affected by Bug 6 (name/path swap): `applicant_name` holds file paths and `file_path` holds names.
- Record 5 has a floating-point total of `0.30000000000000004` instead of `0.30` (caused by Bug 2's floating-point arithmetic).
- Record 4 has a Bangla name stored as a file path and an empty-looking filename (`output/.docx`) — caused by Bug 7.

---

## Part 3: Extensions

### Extension 1: Reference number (optional)
- **What:** Added optional `reference_number` field to `ApplicationRequest`.
- **How:** If provided, the Word document shows `Reference No: <value>` directly under the applicant name. If not provided, the entire line is hidden using a docxtpl `{%p if %}` conditional block — no empty line, no "None".
- **Files changed:** `app/models.py`, `app/services.py`, `templates/application_template.docx`

### Extension 2: Currency
- **What:** Added optional `currency` field (default `"BDT"`) to `ApplicationRequest`.
- **How:** When provided, every amount in the document shows with the currency prefix (e.g. `USD 15.00`). When not provided, amounts display without a prefix to maintain backward compatibility. The `format_amount()` function accepts an optional `currency` parameter.
- **Files changed:** `app/models.py`, `app/services.py`, `app/utils.py`

### Extension 3: Input validation
- **What:** Invalid requests now return HTTP 422 with clear messages instead of 500 errors or nonsense documents.
- **Validations added:**
  - `items` cannot be empty
  - Every `amount` must be greater than 0
  - `application_date` must be a valid date in `YYYY-MM-DD` format (e.g. `2026-02-30` is rejected)
  - `application_date` cannot be in the future
- **Files changed:** `app/models.py` (Pydantic field validators and model validator)

### Extension 4: Monthly report with database migration
- **What:** Store `application_date` for every new document. Auto-migrate old databases. New report endpoint.
- **Migration:** On startup, `init_db()` checks if the `application_date` column exists. If not, it adds the column and backfills old records using the date part of `created_at`. No existing records are lost.
- **Endpoint:** `GET /reports/monthly?year=2026` returns per-month stats. Grouping and summing are done in SQL (`GROUP BY`, `SUM`, `COUNT`), not in a Python loop.
- **Files changed:** `app/db.py`, `app/main.py`

### Extension 5: Download endpoint
- **What:** Added `GET /documents/{id}/download` to retrieve the generated `.docx` file.
- **How:** Looks up the document record by ID, checks the file exists on disk, and returns it as a downloadable file. Returns HTTP 404 if the ID does not exist or the file is missing.
- **Files changed:** `app/main.py`
