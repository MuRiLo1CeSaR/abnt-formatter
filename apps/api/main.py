"""API FastAPI — recebe JSON estrutural e gera .docx formatado ABNT."""
import io
import uuid
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import List, Optional

from abnt import build_document
from linter import lint_document
import jobs

app = FastAPI(title="ABNT Formatter API", version="1.0.0")


class Run(BaseModel):
    text: str
    bold: bool = False
    italic: bool = False
    underline: bool = False


class Element(BaseModel):
    type: str
    level: Optional[int] = None
    text: Optional[str] = None
    runs: Optional[List[Run]] = None
    items: Optional[List[str]] = None
    headers: Optional[List[str]] = None
    rows: Optional[List[List[str]]] = None
    caption: Optional[str] = None


class Metadata(BaseModel):
    title: str
    author: str
    institution: Optional[str] = None
    course: Optional[str] = None
    city: Optional[str] = None
    year: Optional[str] = None


class FormatRequest(BaseModel):
    version: str = "1.0.0"
    metadata: Metadata
    elements: List[Element]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/lint")
def lint(request: FormatRequest):
    return {"valid": len(problems := lint_document(request.model_dump())) == 0, "problems": problems}


@app.post("/format")
def format_doc(request: FormatRequest):
    try:
        doc = build_document(request.model_dump())
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Erro ao gerar documento: {e}")

    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)

    filename = f"documento_abnt_{uuid.uuid4().hex[:8]}.docx"
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@app.post("/format/async")
def format_async(request: FormatRequest):
    """Enfileira a formatação no Redis (RQ) e retorna o job_id para polling."""
    problems = lint_document(request.model_dump())
    if problems:
        raise HTTPException(status_code=422, detail={"lint": problems})
    job_id = jobs.enqueue_format(request.model_dump())
    return {"job_id": job_id, "status": "queued"}


@app.get("/jobs/{job_id}")
def job_status(job_id: str):
    job = jobs.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="job não encontrado")
    status = job.get_status()
    result = None
    if status == "finished":
        result = {"download_url": jobs.generate_presigned_url(job.result)}
    elif status == "failed":
        result = {"error": str(job.exc_info)}
    return {"job_id": job_id, "status": status, "result": result}


@app.get("/download/{filename}")
def download(filename: str):
    import os
    from fastapi.responses import FileResponse
    path = os.path.join(jobs.OUTPUT_DIR, filename)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="arquivo expirado ou inexistente")
    return FileResponse(
        path,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=filename,
    )