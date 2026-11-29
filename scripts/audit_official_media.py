"""Auditoria de mídia visual com provas ENADE já baixadas do manifesto.

Não converte imagens em LaTeX/Mermaid, não atribui automaticamente uma mídia
a uma questão e não substitui a avaliação manual de 50 questões da #23.
"""
from __future__ import annotations

import argparse
import json
import os
from collections import Counter
from pathlib import Path

import fitz

from scripts.download_enade import sha256_file
from scripts.extract_enade import extract_manifest
from scripts.media_audit import scan

ROOT = Path(__file__).resolve().parents[1]
COURSES = ("Enfermagem", "Fisioterapia")


def audit_media(
    manifest: Path,
    raw_dir: Path,
    *,
    previews_dir: Path | None = None,
    max_items: int = 3000,
) -> dict:
    questions, proofs = extract_manifest(manifest, raw_dir, list(COURSES))
    if len(proofs) != 2 or {row["curso"] for row, _, _ in proofs} != set(COURSES):
        raise ValueError("Auditoria exige as duas provas oficiais 2023 do manifesto")
    if any(row["ano"] != "2023" for row, _, _ in proofs):
        raise ValueError("Auditoria limitada à edição 2023")

    entries = []
    summaries = []
    for row, pdf, url in proofs:
        course = row["curso"]
        folder = previews_dir / course.lower() if previews_dir else None
        media = scan(pdf, source_url=url, questions=questions,
                     previews_dir=folder, max_items=max_items)
        groups = Counter(item["kind"] for item in media["items"])
        with fitz.open(pdf) as document:
            page_count = document.page_count
        summaries.append({
            "course": course,
            "source_pdf": url,
            "source_file": pdf.name,
            "pdf_sha256": sha256_file(pdf),
            "pdf_pages": page_count,
            "number_of_structured_questions": sum(q.course == course for q in questions),
            "media_candidates": dict(sorted(groups.items())),
            "media_items": len(media["items"]),
            "warnings": media["warnings"],
        })
        for item in media["items"]:
            # Preserve page/coordinates and potential question links. No
            # unvalidated converted Markdown becomes a trusted answer.
            entries.append({"course": course, **item})

    with_candidates = sum(bool(x["question_candidates"]) for x in entries)
    # Página 3 de Enfermagem contém a questão 01 e três fotografias
    # verificadas visualmente no PDF institucional. Guardar metadados
    # posicionais, sem atribuição automática de uma figura à questão.
    inspected_page = [
        {
            "id": item["id"],
            "kind": item["kind"],
            "bbox_pt": item["bbox_pt"],
            "question_candidates": item["question_candidates"],
        }
        for item in entries
        if item["course"] == "Enfermagem"
        and item["page"] == 3
        and item["kind"] == "raster_image"
    ]
    return {
        "status": "media_candidates_pending_human_review",
        "sources": summaries,
        "total_candidates": len(entries),
        "enfermagem_page_3_raster_candidates": inspected_page,
        "candidates_with_question_on_same_page": with_candidates,
        "number_of_verified_conversions": 0,
        "human_revisions_recorded": 0,
        "items": entries,
        "limitations": (
            "Correspondência por página NÃO prova que uma figura pertença a "
            "uma questão; a mesma página pode conter elementos decorativos. "
            "Imagens vetoriais não rasterizadas podem não ser capturadas. "
            "As propostas Markdown de tabelas não foram validadas."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=ROOT / "data/manifest.csv")
    parser.add_argument("--raw-dir", type=Path, default=ROOT / "data/raw")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--previews-dir", type=Path)
    parser.add_argument("--max-items", type=int, default=3000)
    args = parser.parse_args()

    if args.output.resolve() == args.manifest.resolve():
        parser.error("Saída não pode substituir o manifesto")
    if args.output.resolve().parent == args.raw_dir.resolve():
        parser.error("Saída JSON não pode ficar no diretório de PDFs originais")
    result = audit_media(args.manifest, args.raw_dir,
                         previews_dir=args.previews_dir, max_items=args.max_items)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.output.with_name(args.output.name + ".tmp")
    try:
        temporary.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                             encoding="utf-8")
        os.replace(temporary, args.output)
    finally:
        temporary.unlink(missing_ok=True)

    print(json.dumps({
        "status": result["status"],
        "sources": result["sources"],
        "total_candidates": result["total_candidates"],
        "candidates_with_question_on_same_page": result["candidates_with_question_on_same_page"],
        "number_of_verified_conversions": 0,
        "enfermagem_page_3_raster_candidates": result["enfermagem_page_3_raster_candidates"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
