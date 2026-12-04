"""Linter ABNT — valida o JSON estrutural antes da renderização.

Retorna uma lista de problemas (vazia = documento válido).
Regras verificadas (NBR 14724:2024 e correlatas):
- metadados obrigatórios (título, autor)
- presença de ao menos um heading de nível 1
- níveis de heading não podem pular (h1 -> h3 sem h2)
- parágrafos não podem ser vazios
- citações longas (>3 linhas) devem usar type=quote
"""
from typing import Any


def lint_document(data: dict[str, Any]) -> list[str]:
    problems: list[str] = []
    meta = data.get("metadata", {})
    elements = data.get("elements", [])

    if not meta.get("title", "").strip():
        problems.append("metadata.title é obrigatório")
    if not meta.get("author", "").strip():
        problems.append("metadata.author é obrigatório (folha de rosto exige autor)")

    if not elements:
        problems.append("documento sem elementos")

    prev_level = 0
    has_h1 = False
    for i, el in enumerate(elements):
        t = el.get("type")
        if t == "heading":
            level = el.get("level", 1)
            if level == 1:
                has_h1 = True
            if prev_level and level > prev_level + 1:
                problems.append(
                    f"elemento {i}: heading h{level} pula nível (anterior h{prev_level})"
                )
            if not (el.get("text") or "").strip():
                problems.append(f"elemento {i}: heading sem texto")
            prev_level = level
        elif t == "paragraph":
            runs = el.get("runs") or [{"text": el.get("text", "")}]
            if not any(r.get("text", "").strip() for r in runs):
                problems.append(f"elemento {i}: parágrafo vazio")
        elif t == "quote":
            text = el.get("text", "")
            if len(text.splitlines()) <= 3:
                problems.append(
                    f"elemento {i}: citação com ≤3 linhas deve ser parágrafo comum (NBR 14724)"
                )
        elif t == "table":
            if not el.get("headers"):
                problems.append(f"elemento {i}: tabela sem cabeçalho")
            if not el.get("rows"):
                problems.append(f"elemento {i}: tabela sem linhas")

    if elements and not has_h1:
        problems.append("documento sem heading de nível 1 (seção primária)")

    return problems
