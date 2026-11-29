"""Aplica APENAS objetos de conhecimento revisados contra páginas oficiais.

Não inventa competências; não classifica questões por LLM ou palavra-chave.
Dados curados e sua procedência ficam em evidence/official_topics_2023.csv.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import unicodedata
from collections import Counter
from pathlib import Path

from app.schema import Question

ROOT = Path(__file__).resolve().parents[1]
CURATED = ROOT / "evidence" / "official_topics_2023.csv"
REQUIRED = {
    "ano", "curso", "secao", "numero", "tipo", "pagina_pdf", "source_pdf",
    "trecho_conferido", "objeto_conhecimento", "origem_da_revisao",
}


def normalized(value: str) -> str:
    value = unicodedata.normalize("NFKD", value)
    value = "".join(c for c in value if not unicodedata.combining(c)).casefold()
    return " ".join(value.split())


def read_curated(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames is None or set(reader.fieldnames) != REQUIRED:
            raise ValueError("Colunas do catálogo de temas inesperadas")
        rows = list(reader)
    if not rows:
        raise ValueError("Sem temas curados")
    return rows


def apply(questions: list[Question], curated: list[dict[str, str]]) -> tuple[list[Question], dict]:
    indexes = {}
    for i, question in enumerate(questions):
        key = (question.year, question.course, question.section,
               question.number, question.question_type)
        if key in indexes:
            raise ValueError(f"Questão duplicada no JSONL: {key}")
        indexes[key] = i

    target_tags = {}
    seen_rows = set()
    for row in curated:
        if set(row) != REQUIRED or any(
            not isinstance(v, str) or not v.strip() for v in row.values()
        ):
            raise ValueError("Linha de tema tem campos ausentes ou inesperados")
        try:
            key = (int(row["ano"]), row["curso"], row["secao"],
                   int(row["numero"]), row["tipo"])
            page = int(row["pagina_pdf"])
        except ValueError as exc:
            raise ValueError("Ano, número e página devem ser inteiros") from exc
        topic = row["objeto_conhecimento"].strip()
        marker = (*key, topic.casefold())
        if marker in seen_rows:
            raise ValueError("Associação temática duplicada")
        seen_rows.add(marker)
        if key not in indexes:
            raise ValueError(f"Questão-alvo ausente do acervo: {key}")
        question = questions[indexes[key]]
        if page < 1 or page not in question.source_pages:
            raise ValueError(f"Página de origem divergente para {key}: {page}")
        if row["source_pdf"] != question.source_pdf or not question.source_pdf.startswith(
            "https://riep.inep.gov.br/bitstreams/"
        ):
            raise ValueError(f"PDF de origem divergente para {key}")
        searchable = normalized((question.context or "") + "\n" + question.statement)
        if normalized(row["trecho_conferido"]) not in searchable:
            raise ValueError(
                f"Trecho esperado não consta em contexto/enunciado de {key}; "
                "revisar PDF e extração antes de associar tema"
            )
        target_tags.setdefault(indexes[key], []).append(topic)

    updated = []
    for index, question in enumerate(questions):
        if index not in target_tags:
            updated.append(question)
            continue
        merged = list(question.knowledge_objects)
        for topic in target_tags[index]:
            if topic not in merged:
                merged.append(topic)
        updated.append(Question.model_validate(
            question.model_copy(update={"knowledge_objects": merged}).model_dump()
        ))

    counts = Counter(q.course for i, q in enumerate(updated) if i in target_tags)
    report = {
        "status": "temas_curados_com_prova_documental",
        "questoes_com_temas": len(target_tags),
        "associacoes_validadas": len(curated),
        "por_curso": dict(sorted(counts.items())),
        "documentos_preservados": len(questions),
        "competencias_inferidas": 0,
        "metodo": "associacao manual com URL/pagina e frase explicita verificada na prova",
        "limites": "apenas tres questoes; nao demonstra mapeamento integral de competencias",
    }
    return updated, report


def _atomic_write(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    try:
        temp.write_text(value, encoding="utf-8")
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--catalog", type=Path, default=CURATED)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args(argv)
    sources = {args.input.resolve(), args.catalog.resolve()}
    if args.output.resolve() in sources or (
        args.report and
        (args.report.resolve() in sources or args.report.resolve() == args.output.resolve())
    ):
        parser.error("Saídas devem ser distintas entre si e das entradas")
    questions = [
        Question.model_validate_json(line)
        for line in args.input.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    updated, report = apply(questions, read_curated(args.catalog))
    _atomic_write(args.output, "".join(
        json.dumps(q.model_dump(mode="json"), ensure_ascii=False) + "\n"
        for q in updated
    ))
    if args.report:
        _atomic_write(args.report, json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
