"""Testes unitários: regras ABNT (abnt.py), linter e API (main.py)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/../apps/api")

from fastapi.testclient import TestClient
from main import app
from abnt import build_document
from linter import lint_document

client = TestClient(app)


def sample_doc():
    return {
        "version": "1.0.0",
        "metadata": {"title": "Teste", "author": "Autor"},
        "elements": [
            {"type": "heading", "level": 1, "text": "1 Introdução"},
            {"type": "paragraph", "runs": [{"text": "Texto"}]},
        ],
    }


# ---------- regras ABNT (margens / fontes) ----------

def test_margins_abnt():
    doc = build_document(sample_doc())
    s = doc.sections[0]
    assert abs(s.top_margin.cm - 3.0) < 0.01
    assert abs(s.left_margin.cm - 3.0) < 0.01
    assert abs(s.bottom_margin.cm - 2.0) < 0.01
    assert abs(s.right_margin.cm - 2.0) < 0.01


def _find_para(doc, text):
    for p in doc.paragraphs:
        if p.text.strip() == text:
            return p
    raise AssertionError(f"parágrafo não encontrado: {text!r}")


def test_body_font_and_size():
    doc = build_document(sample_doc())
    para = _find_para(doc, "Texto")
    run = para.runs[0]
    assert run.font.name == "Arial"
    assert run.font.size.pt == 12
    assert para.paragraph_format.line_spacing == 1.5


def test_quote_recuo_e_tamanho():
    data = sample_doc()
    data["elements"].append({"type": "quote", "text": "x" * 300})
    doc = build_document(data)
    quote = doc.paragraphs[-1]
    assert abs(quote.paragraph_format.left_indent.cm - 4.0) < 0.01
    assert quote.runs[0].font.size.pt == 10
    assert quote.paragraph_format.line_spacing == 1.0


def test_heading_uppercase_level1():
    doc = build_document(sample_doc())
    h = _find_para(doc, "1 INTRODUÇÃO")
    assert h.runs[0].bold is True


def test_table_rendered():
    data = sample_doc()
    data["elements"].append({
        "type": "table",
        "headers": ["A", "B"],
        "rows": [["1", "2"]],
        "caption": "Tabela 1 — teste",
    })
    doc = build_document(data)
    assert len(doc.tables) == 1
    assert doc.tables[0].rows[0].cells[0].text == "A"


# ---------- linter ----------

def test_linter_ok():
    assert lint_document(sample_doc()) == []


def test_linter_missing_author():
    data = sample_doc()
    data["metadata"]["author"] = ""
    assert any("author" in p for p in lint_document(data))


def test_linter_heading_skip():
    data = sample_doc()
    data["elements"] = [
        {"type": "heading", "level": 1, "text": "1 A"},
        {"type": "heading", "level": 3, "text": "pulo"},
    ]
    assert any("pula nível" in p for p in lint_document(data))


def test_linter_short_quote():
    data = sample_doc()
    data["elements"].append({"type": "quote", "text": "curta"})
    assert any("≤3 linhas" in p for p in lint_document(data))


def test_linter_empty_paragraph():
    data = sample_doc()
    data["elements"].append({"type": "paragraph", "text": "   "})
    assert any("vazio" in p for p in lint_document(data))


# ---------- API ----------

def test_health():
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_format_endpoint_returns_docx():
    r = client.post("/format", json=sample_doc())
    assert r.status_code == 200
    assert "wordprocessingml" in r.headers["content-type"]
    assert len(r.content) > 1000


def test_lint_endpoint():
    r = client.post("/lint", json=sample_doc())
    assert r.status_code == 200 and r.json()["valid"] is True

    bad = sample_doc()
    bad["metadata"]["author"] = ""
    r2 = client.post("/lint", json=bad)
    assert r2.json()["valid"] is False
    assert r2.json()["problems"]


def test_format_invalid_payload_422():
    r = client.post("/format", json={"version": "1.0.0"})
    assert r.status_code == 422


def test_jobs_unknown_404():
    r = client.get("/jobs/nao-existe")
    assert r.status_code == 404


def test_format_async_lint_rejeita_sem_redis():
    # doc inválido (sem autor) deve ser recusado pelo linter antes de enfileirar
    bad = sample_doc()
    bad["metadata"]["author"] = ""
    r = client.post("/format/async", json=bad)
    assert r.status_code == 422
    assert "lint" in r.json()["detail"]