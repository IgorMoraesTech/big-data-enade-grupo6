"""Portão de qualidade RF04: propostas estruturadas NÃO equivalem a revisão visual.

Confronta inventário da PR #73 com PDFs originais por SHA-256 e geometria.
O script não usa LLM/OCR e não altera o catálogo de questões do Álvaro.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

import fitz

MAX_CHARS = 16000
ALLOWED = {
    "table_candidate": {"markdown"},
    "math_text_candidate": {"latex"},
    "raster_image": {"preserve_original", "mermaid"},
}


def markdown_cells(row: str) -> list[str]:
    """Divide apenas barras não escapadas, preservando células com pipe literal."""
    row = row.strip()
    if row.startswith("|"):
        row = row[1:]
    if row.endswith("|") and not row.endswith(r"\|"):
        row = row[:-1]
    return [cell.strip() for cell in re.split(r"(?<!\\)\|", row)]


def check_format(kind: str, format_name: str, content: str) -> None:
    if kind not in ALLOWED or format_name not in ALLOWED[kind]:
        raise ValueError("Formato não permitido para o tipo de mídia")
    if not isinstance(content, str) or not content.strip() or len(content) > MAX_CHARS:
        raise ValueError("Conteúdo vazio ou excessivo")
    if format_name == "preserve_original":
        if content != "preserve_original":
            raise ValueError("Preservação exige marcador explícito")
    elif format_name == "mermaid":
        lines = [line.strip() for line in content.splitlines() if line.strip() and not line.lstrip().startswith("%%")]
        if not lines or not re.fullmatch(r"(?:flowchart|graph)\\s+(?:LR|TD|TB)", lines[0]):
            raise ValueError("Mermaid exige flowchart LR/TD/TB")
        edge = re.compile(r"[A-Za-z][\\w-]*(?:\\[[^]\\n]{1,100}\\]|\\([^()\\n]{1,100}\\))?\\s*-->\\s*[A-Za-z][\\w-]*(?:\\[[^]\\n]{1,100}\\]|\\([^()\\n]{1,100}\\))?;?")
        if len(lines) < 2 or len(lines) > 20 or any(not edge.fullmatch(line) for line in lines[1:]):
            raise ValueError("Fluxograma fora do subconjunto suportado no frontend")
    elif format_name == "markdown":
        rows = [markdown_cells(line) for line in content.splitlines() if line.strip()]
        if len(rows) < 3 or len(rows[0]) < 2:
            raise ValueError("Tabela sem cabeçalho/separador/linhas")
        if any(len(row) != len(rows[0]) for row in rows):
            raise ValueError("Número de colunas inconsistente")
        if any(not cell for cell in rows[0]):
            raise ValueError("Cabeçalho vazio")
        if any(not re.fullmatch(r":?-{3,}:?", cell) for cell in rows[1]):
            raise ValueError("Separador Markdown inválido")
    elif format_name == "latex":
        if content.count("{") != content.count("}") or content.count(r"\(") != content.count(r"\)"):
            raise ValueError("Delimitadores LaTeX desequilibrados")
        if re.search(r"\\(?:input|include|write|catcode|newcommand|def)\b", content):
            raise ValueError("Comando LaTeX proibido")


def validate(audit: dict, proposals: list[dict], pdfs: dict[str, Path]) -> dict:
    """Somente validação de integridade e sintaxe; nunca atesta fidelidade semântica."""
    sources = {s["course"]: s for s in audit["sources"]}
    items = {(x["course"], x["id"]): x for x in audit["items"]}
    if len(items) != len(audit["items"]):
        raise ValueError("IDs duplicados no inventário")
    if set(sources) != set(pdfs):
        raise ValueError("Fontes esperadas não correspondem aos PDFs fornecidos")
    for course, source in sources.items():
        path = Path(pdfs[course])
        if hashlib.sha256(path.read_bytes()).hexdigest() != source["pdf_sha256"]:
            raise ValueError(f"SHA-256 diferente: {course}")
        with fitz.open(path) as document:
            if document.page_count != source["pdf_pages"]:
                raise ValueError(f"Contagem de páginas diferente: {course}")
    seen = set()
    results = []
    for proposal in proposals:
        course, media_id = proposal["course"], proposal["media_id"]
        key = (course, media_id)
        if key in seen:
            raise ValueError(f"Proposta duplicada: {key}")
        seen.add(key)
        if key not in items:
            raise ValueError(f"Mídia não consta no inventário: {key}")
        item = items[key]
        source = sources[course]
        if item["source_pdf"] != source["source_pdf"]:
            raise ValueError(f"URL divergente: {key}")
        if item["review_status"] != "pending_human_review" or item["conversion_verified"] is not False:
            raise ValueError(f"Inventário tem status inesperado: {key}")
        with fitz.open(pdfs[course]) as document:
            page = item["page"]
            if not isinstance(page, int) or not 1 <= page <= document.page_count:
                raise ValueError(f"Página inválida: {key}")
            coordinates = item["bbox_pt"]
            if len(coordinates) != 4 or any(not isinstance(v, (int, float)) for v in coordinates):
                raise ValueError(f"Coordenadas inválidas: {key}")
            box = fitz.Rect(coordinates)
            if box.is_empty or not document[page - 1].rect.contains(box):
                raise ValueError(f"Retângulo fora da página: {key}")
        check_format(item["kind"], proposal["format"], proposal["content"])
        results.append({
            "course": course, "media_id": media_id,
            "source_pdf": source["source_pdf"], "pdf_sha256": source["pdf_sha256"],
            "page": item["page"], "bbox_pt": item["bbox_pt"],
            "kind": item["kind"], "format": proposal["format"],
            "content": proposal["content"],
            "structural_validation": "passed",
            "review_status": "pending_visual_fidelity_review",
            "conversion_verified": False,
        })
    return {"status": "structural_validation_only",
            "number_of_verified_conversions": 0, "items": results}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", required=True, type=Path)
    parser.add_argument("--proposals", required=True, type=Path)
    parser.add_argument("--pdf-enfermagem", required=True, type=Path)
    parser.add_argument("--pdf-fisioterapia", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    inputs = (args.audit, args.proposals, args.pdf_enfermagem, args.pdf_fisioterapia)
    if args.output.resolve() in {p.resolve() for p in inputs}:
        parser.error("Saída não pode sobrescrever entradas")
    proposals = json.loads(args.proposals.read_text(encoding="utf-8"))
    if not isinstance(proposals, list):
        parser.error("Propostas devem ser lista JSON")
    result = validate(
        json.loads(args.audit.read_text(encoding="utf-8")), proposals,
        {"Enfermagem": args.pdf_enfermagem, "Fisioterapia": args.pdf_fisioterapia},
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temp = args.output.with_name(args.output.name + ".tmp")
    try:
        temp.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        temp.replace(args.output)
    finally:
        temp.unlink(missing_ok=True)
    print(json.dumps({"status": result["status"], "checked": len(result["items"]),
                      "verified": 0}, ensure_ascii=False))


if __name__ == "__main__":
    main()
