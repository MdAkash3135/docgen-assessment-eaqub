from pathlib import Path
from typing import Optional

from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse

from app import db
from app.models import ApplicationRequest
from app.services import build_context, convert_to_pdf, render_document

_idempotency_cache: dict[str, dict] = {}

app = FastAPI(title="Application Document Generator")

db.init_db()


def get_db_path():
    return None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/generate")
def generate(
    request: ApplicationRequest,
    background_tasks: BackgroundTasks,
    db_path=Depends(get_db_path),
    x_idempotency_key: Optional[str] = Header(None),
):
    if x_idempotency_key and x_idempotency_key in _idempotency_cache:
        return _idempotency_cache[x_idempotency_key]

    data = request.model_dump()
    context = build_context(data)
    file_path = render_document(context)
    doc_id = db.save_document(
        context["applicant_name"], str(file_path), context["total"],
        application_date=data["application_date"],
        db_path=db_path,
    )
    background_tasks.add_task(convert_to_pdf, str(file_path))
    result = {
        "id": doc_id,
        "file_path": str(file_path),
        "total": context["total_display"],
    }

    if x_idempotency_key:
        _idempotency_cache[x_idempotency_key] = result

    return result


@app.get("/documents")
def documents(name: Optional[str] = None, db_path=Depends(get_db_path)):
    if name:
        return db.search_documents(name, db_path=db_path)
    return db.list_documents(db_path=db_path)


@app.get("/documents/{doc_id}/download")
def download_document(doc_id: int, db_path=Depends(get_db_path)):
    record = db.get_document(doc_id, db_path=db_path)
    if not record:
        raise HTTPException(status_code=404, detail="Document not found")
    file_path = Path(record["file_path"])
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Document file is missing")
    return FileResponse(
        path=file_path,
        filename=file_path.name,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )


@app.get("/reports/monthly")
def monthly_report(year: int, db_path=Depends(get_db_path)):
    return db.monthly_report(year, db_path=db_path)
