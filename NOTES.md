# NOTES — How a `/generate` Request Works

1. A client sends a **POST /generate** with JSON (applicant name, address, date, items, etc.).
2. FastAPI validates the JSON against the `ApplicationRequest` Pydantic model in `models.py`. Missing required fields or wrong types are rejected automatically.
3. `main.py` calls `build_context(data)` in `services.py`, which assembles a dictionary for the Word template: it formats the date, formats each item's amount for display, calculates the total, and counts items.
4. `render_document(context)` loads the Word template (`templates/application_template.docx`) using `docxtpl`, fills it with the context dictionary, and saves the result to the `output/` folder.
5. `db.save_document()` inserts a record (applicant name, file path, total amount, timestamp) into a SQLite database (`documents.db`) and returns the new record's ID.
6. The endpoint returns the document ID, file path, and formatted total to the client.

## Risks I noticed

- **Mutable default argument** in `build_context(data, context={})`: the same dict is reused across calls, so data from one request can leak into the next — a serious data-integrity bug.
- **SQL injection** in `search_documents()`: the name parameter is interpolated directly into the SQL string with an f-string instead of using parameterised queries.
- **No uniqueness in filenames**: names that produce the same sanitised output (e.g. two Bangla names) overwrite each other's documents.
- **No input validation beyond types**: there is no check for empty items, negative amounts, or future dates — the service will silently generate a nonsense document.
