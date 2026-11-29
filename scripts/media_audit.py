"""Inventário auditável de imagens/tabelas em PDFs, SEM inferência visual.

Cada item mantém página física e retângulo PDF. O vínculo opcional a questões
é uma lista de candidatas por página, NÃO uma atribuição automática validada.
Exemplos:
  python -m scripts.media_audit --pdf data/raw/2023_PV_fisioterapia.pdf \
    --source-url https://... --output data/output/medias_fisioterapia.json
  python -m scripts.media_audit --pdf caminho.pdf --output data/output/midias.json \
    --jsonl data/output/questoes.jsonl --previews-dir data/output/previews
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

import fitz

from app.schema import Question

MAX_PREVIEWS = 100
MAX_ITEMS = 1000
MAX_TEXT_CHARS = 6000


def _rect(value) -> list[float]:
    return [round(float(v), 2) for v in value]


def _markdown(rows) -> str | None:
    """Formato para revisão humana, não uma conversão semanticamente validada."""
    if not rows or not rows[0] or len(rows[0]) < 2:
        return None
    width = len(rows[0])
    lines = []
    for cells in rows[:30]:
        if len(cells) != width:
            return None
        parts = [
            str(item or "").replace("\n", " ").replace("\r", " ")
            .replace("|", r"\|").strip()[:200]
            for item in cells
        ]
        lines.append("| " + " | ".join(parts) + " |")
    lines.insert(1, "| " + " | ".join(["---"] * width) + " |")
    return "\n".join(lines)


def _question_candidates(questions: list[Question], url: str, page: int):
    return sorted(
        q.id for q in questions
        if q.source_pdf == url and page in q.source_pages
    )


def scan(pdf: Path, source_url: str = "", questions: list[Question] | None = None,
         previews_dir: Path | None = None, *, max_items: int = MAX_ITEMS) -> dict:
    if max_items < 1 or max_items > 5000:
        raise ValueError("max_items deve estar entre 1 e 5000")
    questions = questions or []
    if questions and not source_url:
        raise ValueError("source_url é obrigatório para associar questões candidatas")
    if not pdf.is_file():
        raise FileNotFoundError(pdf)
    data = []
    warnings = []
    previews = 0
    with fitz.open(pdf) as doc:
        if not doc.is_pdf or doc.page_count < 1:
            raise ValueError("A fonte precisa ser um PDF válido com páginas")
        page_count = doc.page_count
        for page_idx, page in enumerate(doc):
            page_num = page_idx + 1
            candidates = _question_candidates(questions, source_url, page_num)

            def add(kind: str, bbox, extra=None):
                if len(data) >= max_items:
                    raise ValueError(
                        f"Limite de {max_items} itens atingido. Use filtros/"
                        " arquivos menores; não truncar evidência silenciosamente."
                    )
                nonlocal previews
                box = fitz.Rect(bbox) & page.rect
                if box.is_empty or box.width < 2 or box.height < 2:
                    return
                position = _rect(box)
                identity = f"{source_url}|{pdf.name}|{page_num}|{kind}|{position}"
                asset_id = hashlib.sha256(identity.encode()).hexdigest()[:20]
                item = {
                    "id": asset_id,
                    "kind": kind,
                    "source_pdf": source_url or None,
                    "source_file": pdf.name,
                    "page": page_num,
                    "bbox_pt": position,
                    "question_candidates": candidates,
                    "review_status": "pending_human_review",
                    "conversion_verified": False,
                }
                if extra:
                    item.update(extra)
                if previews_dir is not None and previews < MAX_PREVIEWS:
                    previews_dir.mkdir(parents=True, exist_ok=True)
                    target = previews_dir / f"{asset_id}.png"
                    # Renderiza só o recorte original: evita inventar semântica
                    pix = page.get_pixmap(clip=box, matrix=fitz.Matrix(1.5, 1.5),
                                         alpha=False)
                    pix.save(target)
                    item["preview_path"] = str(target)
                    previews += 1
                data.append(item)

            # Imagens raster inseridas no PDF, inclusive inline.
            # O mesmo objeto em duas regiões produz dois registros posicionais.
            try:
                images = page.get_image_info(hashes=False, xrefs=False)
            except Exception as exc:
                warnings.append(f"Página {page_num}: imagens não inspecionadas: {exc}")
                images = []
            for img in images:
                width, height = img.get("width", 0), img.get("height", 0)
                if width < 16 or height < 16:  # descarta ícones minúsculos
                    continue
                add("raster_image", img["bbox"],
                    {"width_px": width, "height_px": height})

            # PyMuPDF detecta tabelas heurísticamente, inclusive desenhadas
            # com linhas vetoriais; células e retângulos exigem revisão.
            try:
                found = page.find_tables()
                tables = list(found.tables)
            except Exception as exc:
                warnings.append(f"Página {page_num}: tabelas não inspecionadas: {exc}")
                tables = []
            for table in tables:
                try:
                    extracted = table.extract()
                except Exception as exc:
                    warnings.append(f"Página {page_num}: células não lidas: {exc}")
                    extracted = []
                add("table_candidate", table.bbox, {
                    "rows": len(extracted),
                    "columns": len(extracted[0]) if extracted else 0,
                    "markdown_candidate": _markdown(extracted),
                })

            # Fórmulas em fontes matemáticas são apenas pistas: SEM LaTeX inventado.
            # Detecta caracteres/operadores frequentes; não valida significado.
            for block in page.get_text("blocks"):
                if len(block) < 7 or block[6] != 0:
                    continue
                value = block[4].strip()
                if not value or len(value) > MAX_TEXT_CHARS:
                    continue
                if re.search(r"[∑∫√≤≥≠∞∂≈∈∇]|\b(?:sen|cos|log)\s*\(", value):
                    add("math_text_candidate", block[:4], {
                        "raw_text": value[:1200],
                        "latex_candidate": None,
                    })
    return {
        "source_pdf": source_url or None,
        "source_file": pdf.name,
        "pages": page_count,
        "items": data,
        "warnings": warnings,
        "verified_conversions": 0,
        "note": "Candidatos automáticos: não substituir validação manual por PDF/página.",
    }


def load_questions(path: Path) -> list[Question]:
    questions = []
    ids = set()
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            q = Question.model_validate_json(line)
            if q.id in ids:
                raise ValueError(f"ID duplicado na linha {number}: {q.id}")
            ids.add(q.id)
            questions.append(q)
    return questions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, required=True)
    parser.add_argument("--source-url", default="")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--jsonl", type=Path)
    parser.add_argument("--previews-dir", type=Path)
    parser.add_argument("--max-items", type=int, default=MAX_ITEMS)
    args = parser.parse_args()
    if args.output.resolve() == args.pdf.resolve():
        parser.error("A saída não pode sobrescrever o PDF de entrada")
    questions = load_questions(args.jsonl) if args.jsonl else []
    result = scan(args.pdf, args.source_url, questions, args.previews_dir,
                  max_items=args.max_items)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.output.with_suffix(args.output.suffix + ".tmp")
    try:
        temporary.write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        temporary.replace(args.output)
    finally:
        temporary.unlink(missing_ok=True)
    kinds = {}
    for entry in result["items"]:
        kinds[entry["kind"]] = kinds.get(entry["kind"], 0) + 1
    print(json.dumps({"status": "candidates_not_verified", "pages": result["pages"],
                      "candidates": kinds, "warnings": len(result["warnings"])},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
