"""API FastAPI — recebe JSON estrutural e gera .docx formatado ABNT."""
import io
import uuid
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import List, Optional

from abnt import build_document
from linter import lint_document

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