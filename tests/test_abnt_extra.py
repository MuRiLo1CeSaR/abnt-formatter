"""Testes extras: regras ABNT (abnt.py) que faltavam e fluxo assíncrono RQ com fakeredis.

Roda com:
    cd /home/ubuntu/abnt-formatter && python -m pytest tests/test_abnt_extra.py -q
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/../apps/api")

import fakeredis
import pytest
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from fastapi.testclient import TestClient
from rq.job import JobStatus

import jobs
from abnt import add_paragraph_abnt, build_document
from main import app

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


def _find_para(doc, text):
    for p in doc.paragraphs:
        if p.text.strip() == text:
            return p
    raise AssertionError(f"parágrafo não encontrado: {text!r}")


# ---------- headings h2/h3 (numeração preservada, alinhamento à esquerda) ----------

def test_heading_h2_h3_numeracao_e_alinhamento():
    data = sample_doc()
    data["elements"] = [
        {"type": "heading", "level": 1, "text": "1 Introdução"},
        {"type": "heading", "level": 2, "text": "1.1 Histórico"},
        {"type": "heading", "level": 3, "text": "1.1.1 Detalhe"},
    ]
    doc = build_document(data)
    h1 = _find_para(doc, "1 INTRODUÇÃO")   # h1 vira maiúsculas e centralizado
    h2 = _find_para(doc, "1.1 Histórico")   # h2/h3 NÃO viram maiúsculas
    h3 = _find_para(doc, "1.1.1 Detalhe")
    assert h1.alignment == WD_ALIGN_PARAGRAPH.CENTER
    # numeração (NBR 6024) preservada literalmente no texto
    assert h2.text == "1.1 Histórico"
    assert h3.text == "1.1.1 Detalhe"
    for h in (h2, h3):
        assert h.alignment == WD_ALIGN_PARAGRAPH.LEFT
        assert h.runs[0].bold is True
        assert h.runs[0].font.name == "Arial"
        assert h.runs[0].font.size.pt == 12
        assert h.paragraph_format.line_spacing == 1.5


# ---------- recuo do primeiro parágrafo (1,25 cm) ----------

def test_recuo_primeiro_paragrafo_1_25cm():
    doc = build_document(sample_doc())
    para = _find_para(doc, "Texto")
    assert abs(para.paragraph_format.first_line_indent.cm - 1.25) < 0.01
    assert para.alignment == WD_ALIGN_PARAGRAPH.JUSTIFY
    assert para.paragraph_format.line_spacing == 1.5


# ---------- espaçamento simples em referências ----------

def test_referencias_espacamento_simples():
    # docs/architecture.md: "simples em citações longas, notas, legendas, referências"
    doc = Document()
    ref = add_paragraph_abnt(
        doc,
        [{"text": "SOBRENOME, N. Título da obra. Cidade: Editora, 2024."}],
        align=WD_ALIGN_PARAGRAPH.LEFT,
        spacing=1.0,
    )
    assert ref.paragraph_format.line_spacing == 1.0
    assert ref.alignment == WD_ALIGN_PARAGRAPH.LEFT
    assert ref.runs[0].font.name == "Arial"
    assert ref.runs[0].font.size.pt == 12


# ---------- citação longa: recuo 4cm sem recuo de primeira linha ----------

def test_quote_sem_recuo_primeira_linha():
    data = sample_doc()
    data["elements"].append({"type": "quote", "text": "x" * 300})
    doc = build_document(data)
    quote = doc.paragraphs[-1]
    assert abs(quote.paragraph_format.left_indent.cm - 4.0) < 0.01
    assert quote.paragraph_format.first_line_indent is None  # recuo de 4cm substitui o de 1,25cm
    assert quote.paragraph_format.line_spacing == 1.0
    assert quote.runs[0].font.size.pt == 10


# ---------- paginação (quebra de página) ----------

def test_pagebreak_gera_quebra_de_pagina():
    data = sample_doc()
    data["elements"] = [
        {"type": "paragraph", "text": "Antes"},
        {"type": "pagebreak"},
        {"type": "paragraph", "text": "Depois"},
    ]
    doc = build_document(data)
    breaks = [
        p for p in doc.paragraphs
        if "w:br" in p._p.xml and 'type="page"' in p._p.xml
    ]
    assert len(breaks) == 1
    assert _find_para(doc, "Antes") is not None
    assert _find_para(doc, "Depois") is not None


# ---------- documento vazio ----------

def test_documento_sem_elementos_renderiza_somente_capa():
    doc = build_document({"metadata": {"title": "Título", "author": "Autor"}, "elements": []})
    assert [p.text for p in doc.paragraphs] == ["TÍTULO", "Autor"]
    s = doc.sections[0]
    assert abs(s.top_margin.cm - 3.0) < 0.01
    assert abs(s.bottom_margin.cm - 2.0) < 0.01


def test_documento_payload_minimo_nao_quebra():
    doc = build_document({})  # sem metadata nem elements
    assert len(doc.paragraphs) == 0
    s = doc.sections[0]
    assert abs(s.left_margin.cm - 3.0) < 0.01
    assert abs(s.right_margin.cm - 2.0) < 0.01


def test_endpoint_format_aceita_elements_vazios():
    data = sample_doc()
    data["elements"] = []
    r = client.post("/format", json=data)
    assert r.status_code == 200
    assert "wordprocessingml" in r.headers["content-type"]


# ---------- runs com bold/italic combinados ----------

def test_runs_bold_italic_juntos():
    data = sample_doc()
    data["elements"] = [{
        "type": "paragraph",
        "runs": [
            {"text": "normal "},
            {"text": "negrito", "bold": True},
            {"text": "itálico", "italic": True},
            {"text": "negrito+itálico", "bold": True, "italic": True},
        ],
    }]
    doc = build_document(data)
    p = doc.paragraphs[-1]
    assert p.text == "normal negritoitáliconegrito+itálico"
    flags = [(r.text, r.bold, r.italic) for r in p.runs]
    assert flags == [
        ("normal ", False, False),
        ("negrito", True, False),
        ("itálico", False, True),
        ("negrito+itálico", True, True),
    ]
    for r in p.runs:
        assert r.font.name == "Arial"
        assert r.font.size.pt == 12
    assert p.paragraph_format.line_spacing == 1.5
    assert abs(p.paragraph_format.first_line_indent.cm - 1.25) < 0.01


# ---------- fluxo assíncrono (RQ) com fakeredis ----------

class _FakeRedisFactory:
    """Substitui jobs.Redis: from_url() devolve sempre o mesmo FakeStrictRedis."""

    def __init__(self, fake):
        self._fake = fake

    def from_url(self, url, **kwargs):
        return self._fake


@pytest.fixture
def fake_redis(monkeypatch):
    fake = fakeredis.FakeStrictRedis()
    monkeypatch.setattr(jobs, "Redis", _FakeRedisFactory(fake))
    return fake


def test_async_enqueue_e_status_queued(fake_redis):
    r = client.post("/format/async", json=sample_doc())
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "queued"
    job_id = body["job_id"]
    assert job_id

    job = jobs.get_job(job_id)
    assert job is not None
    assert job.get_status() == JobStatus.QUEUED

    r2 = client.get(f"/jobs/{job_id}")
    assert r2.status_code == 200
    assert r2.json()["status"] == "queued"
    assert r2.json()["result"] is None


def test_async_fluxo_completo_worker_finished_e_download(fake_redis):
    r = client.post("/format/async", json=sample_doc())
    assert r.status_code == 200
    job_id = r.json()["job_id"]

    # simula o worker RQ: executa a função do job e marca como finished
    job = jobs.get_job(job_id)
    job.perform()  # roda jobs.process_format_job -> gera o .docx em outputs/
    job.set_status(JobStatus.FINISHED)
    job.save()

    r2 = client.get(f"/jobs/{job_id}")
    assert r2.status_code == 200
    body = r2.json()
    assert body["status"] == "finished"
    download_url = body["result"]["download_url"]
    assert download_url.startswith("/download/")

    r3 = client.get(download_url)
    assert r3.status_code == 200
    assert "wordprocessingml" in r3.headers["content-type"]
    assert len(r3.content) > 1000

    # limpeza do arquivo gerado no teste
    filename = download_url.rsplit("/", 1)[-1]
    os.remove(os.path.join(jobs.OUTPUT_DIR, filename))


def test_async_job_desconhecido_404_com_fakeredis(fake_redis):
    r = client.get("/jobs/id-que-nao-existe")
    assert r.status_code == 404
