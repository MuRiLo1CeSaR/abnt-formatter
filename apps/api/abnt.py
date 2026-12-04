"""Regras de formatação ABNT (NBR 14724:2024 e correlatas) usando python-docx."""
from docx import Document
from docx.shared import Pt, Cm, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.section import WD_ORIENT
import base64, tempfile, os

FONT_BODY = "Arial"
SIZE_BODY = 12
SIZE_QUOTE = 10


def apply_page_margins(section):
    section.top_margin = Cm(3)
    section.left_margin = Cm(3)
    section.bottom_margin = Cm(2)
    section.right_margin = Cm(2)


def set_run_font(run, size=SIZE_BODY, bold=False, italic=False):
    run.font.name = FONT_BODY
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic


def add_heading_abnt(doc, text, level=1):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT if level > 1 else WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing = 1.5
    run = p.add_run(text.upper() if level == 1 else text)
    set_run_font(run, bold=True)
    return p


def add_paragraph_abnt(doc, runs, align=WD_ALIGN_PARAGRAPH.JUSTIFY, spacing=1.5):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.line_spacing = spacing
    p.paragraph_format.first_line_indent = Cm(1.25)
    for r in runs:
        run = p.add_run(r.get("text", ""))
        set_run_font(
            run,
            bold=r.get("bold", False),
            italic=r.get("italic", False),
        )
    return p


def add_quote_abnt(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.left_indent = Cm(4)
    run = p.add_run(text)
    set_run_font(run, size=SIZE_QUOTE)
    return p


def add_list_abnt(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.line_spacing = 1.5
        run = p.add_run(item)
        set_run_font(run)


def add_table_abnt(doc, headers, rows, caption=None):
    if caption:
        cp = doc.add_paragraph()
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = cp.add_run(caption)
        set_run_font(run, size=10, italic=True)
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    for j, h in enumerate(headers):
        cell = table.rows[0].cells[j]
        cell.text = ""
        run = cell.paragraphs[0].add_run(h)
        set_run_font(run, bold=True)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = table.rows[i + 1].cells[j]
            cell.text = ""
            run = cell.paragraphs[0].add_run(val)
            set_run_font(run, size=10)
    return table


def add_image_abnt(doc, src, caption=None):
    """Insere imagem (data URL base64 ou caminho) centralizada, largura máx 16 cm."""
    path = src
    tmp_path = None
    if src and src.startswith("data:"):
        try:
            header, b64 = src.split(",", 1)
            data = base64.b64decode(b64)
            ext = "png"
            if "image/jpeg" in header: ext = "jpg"
            elif "image/png" in header: ext = "png"
            elif "image/gif" in header: ext = "gif"
            tmp = tempfile.NamedTemporaryFile(suffix=f".{ext}", delete=False)
            tmp.write(data); tmp.close()
            path = tmp.name
            tmp_path = path
        except Exception:
            return None
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    try:
        p.add_run().add_picture(path, width=Cm(16))
    except Exception:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)
        return None
    if tmp_path and os.path.exists(tmp_path):
        os.remove(tmp_path)
    if caption:
        cp = doc.add_paragraph()
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = cp.add_run(caption)
        set_run_font(run, size=10, italic=True)
    return p


def add_sumario_abnt(doc, elements):
    """Sumário placeholder: lista headings h1..h3 com marca de página [página]."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("SUMÁRIO")
    set_run_font(run, bold=True)
    doc.add_paragraph()
    for el in elements:
        if el.get("type") == "heading":
            level = el.get("level", 1)
            text = (el.get("text") or "").strip()
            if not text:
                continue
            p2 = doc.add_paragraph()
            p2.paragraph_format.left_indent = Cm(0.5 * max(0, level - 1))
            run2 = p2.add_run(text + " ........................ ")
            set_run_font(run2)
            run3 = p2.add_run("[página]")
            set_run_font(run3, size=10)


def build_document(data: dict) -> Document:
    doc = Document()
    apply_page_margins(doc.sections[0])

    meta = data.get("metadata", {})
    if meta.get("title"):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(meta["title"].upper())
        set_run_font(run, bold=True)
    if meta.get("author"):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(meta["author"])
        set_run_font(run)

    for el in data.get("elements", []):
        t = el.get("type")
        if t == "heading":
            add_heading_abnt(doc, el.get("text", ""), level=el.get("level", 1))
        elif t == "paragraph":
            runs = el.get("runs") or [{"text": el.get("text", "")}]
            add_paragraph_abnt(doc, runs)
        elif t == "quote":
            add_quote_abnt(doc, el.get("text", ""))
        elif t == "list":
            add_list_abnt(doc, el.get("items", []))
        elif t == "table":
            add_table_abnt(doc, el.get("headers", []), el.get("rows", []), el.get("caption"))
        elif t == "pagebreak":
            doc.add_page_break()
        elif t == "image":
            add_image_abnt(doc, el.get("src", ""), el.get("caption"))
        elif t == "sumario":
            add_sumario_abnt(doc, data.get("elements", []))

    return doc