"""Auditoria automática do caminho PDF local → extrator → gabarito oficial.

Não faz revisão humana do enunciado nem substitui a amostra manual de 50 (#23).
Os arquivos em data/raw/ devem ser obtidos das fontes oficiais e ficam fora do Git.
A execução só escreve JSONL e relatório se todas as verificações passarem.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from collections import Counter, defaultdict
from pathlib import Path

import fitz

from app.schema import Question
from scripts.enrich_answers import DEFAULT_KEYS, enrich
from scripts.extract_enade import extract_manifest
from scripts.inventory_enade import load_manifest

ROOT = Path(__file__).resolve().parents[1]
COURSES = ("Enfermagem", "Fisioterapia")
EXPECTED_OBJECTIVE_NUMBERS = set(range(1, 39))
EXPECTED_DISCURSIVE_NUMBERS = {1, 2}
DEFAULT_MANIFEST = ROOT / "data" / "manifest.csv"
DEFAULT_RAW = ROOT / "data" / "raw"
DEFAULT_OUTPUT = ROOT / "data" / "output" / "questoes_com_gabarito.jsonl"
DEFAULT_REPORT = ROOT / "data" / "output" / "auditoria_integracao_2023.json"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(256 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def audit_official_sources(
    manifest_path: Path,
    raw_dir: Path,
    keys_path: Path = DEFAULT_KEYS,
) -> tuple[list[Question], dict]:
    """Verifica contagens, fontes, páginas e gabaritos das duas provas de 2023."""
    inventory = load_manifest(manifest_path)
    proof_rows = {
        row["curso"]: row
        for row in inventory
        if row["tipo_documento"] == "prova"
        and row["ano"] == "2023"
        and row["curso"] in COURSES
    }
    if set(proof_rows) != set(COURSES):
        raise ValueError("Manifesto precisa conter exatamente as duas provas 2023 do recorte")
    for course, row in proof_rows.items():
        if row["modalidade"] or row["caderno"]:
            raise ValueError(f"Variante inesperada no recorte 2023: {course}")

    questions, proofs = extract_manifest(manifest_path, raw_dir, list(COURSES))
    if len(proofs) != len(COURSES) or len(questions) != 80:
        raise ValueError(
            f"Extração incompleta: {len(proofs)} provas e {len(questions)} questões; "
            "esperado 2 provas e 80 questões"
        )

    pages_by_course: dict[str, int] = {}
    sources: dict[str, dict] = {}
    for row, path, url in proofs:
        course = row["curso"]
        if row["ano"] != "2023" or course not in COURSES:
            raise ValueError(f"Prova inesperada selecionada: {course} / {row['ano']}")
        if url != proof_rows[course]["url_oficial"]:
            raise ValueError(f"URL não coincide com manifesto: {course}")
        with fitz.open(path) as doc:
            if not doc.is_pdf or doc.page_count < 1:
                raise ValueError(f"PDF inválido ou vazio: {path}")
            pages = doc.page_count
        pages_by_course[course] = pages
        sources[course] = {
            "url_do_manifesto": url,
            "arquivo_local": path.name,
            "sha256_local": sha256_file(path),
            "tamanho_bytes": path.stat().st_size,
            "paginas_fisicas_pdf": pages,
            "origem_http_verificada_nesta_execucao": False,
        }

    grouped: dict[str, list[Question]] = defaultdict(list)
    seen_ids: set[str] = set()
    for question in questions:
        Question.model_validate(question.model_dump(mode="json"))
        if question.id in seen_ids:
            raise ValueError(f"ID duplicado: {question.id}")
        seen_ids.add(question.id)
        row = proof_rows.get(question.course)
        if row is None or question.year != 2023:
            raise ValueError(f"Curso ou ano inesperado: {question.id}")
        if question.source_pdf != row["url_oficial"]:
            raise ValueError(f"Origem divergente do manifesto: {question.id}")
        if not question.source_pages or any(
            not isinstance(page, int) or page < 1 or page > pages_by_course[question.course]
            for page in question.source_pages
        ):
            raise ValueError(f"Página física fora do PDF original: {question.id}")
        if question.question_type == "objective" and question.alternatives:
            if set(question.alternatives) != set("ABCDE"):
                raise ValueError(f"Alternativas incompletas: {question.id}")
        grouped[question.course].append(question)

    for course in COURSES:
        records = grouped.get(course, [])
        objectives = [q for q in records if q.question_type == "objective"]
        discursives = [q for q in records if q.question_type == "discursive"]
        numbers_obj = [q.number for q in objectives]
        numbers_disc = [q.number for q in discursives]
        if (
            len(records) != 40 or len(objectives) != 38 or len(discursives) != 2
            or len(set(numbers_obj)) != 38
            or set(numbers_obj) != EXPECTED_OBJECTIVE_NUMBERS
            or set(numbers_disc) != EXPECTED_DISCURSIVE_NUMBERS
        ):
            raise ValueError(
                f"Sequência incorreta em {course}: {len(objectives)} objetivas / "
                f"{len(discursives)} discursivas; números {numbers_obj!r} / "
                f"{numbers_disc!r}"
            )

    enriched, counts = enrich(questions, manifest_path, keys_path)
    if len(enriched) != 80 or counts != {
        "com_gabarito": 76, "discursivas_sem_alternativa": 4
    }:
        raise ValueError(f"Gabarito incompleto ou divergente: {counts}")
    for question in enriched:
        if question.annulled:
            raise ValueError(f"Anulação não prevista nos gabaritos 2023: {question.id}")
        if question.question_type == "objective" and question.answer not in "ABCDE":
            raise ValueError(f"Objetiva sem gabarito definitivo: {question.id}")
        if question.question_type == "discursive" and question.answer is not None:
            raise ValueError(f"Discursiva recebeu resposta objetiva: {question.id}")

    report = {
        "status": "auditoria_automatica_aprovada_sem_revisao_humana",
        "questoes_estruturadas": 80,
        "objetivas_com_gabarito": 76,
        "discursivas_sem_alternativa": 4,
        "anuladas_detectadas": 0,
        "questoes_revisadas_manualmente": 0,
        "fontes": sources,
        "verificacoes": [
            "contagem 40 questões por curso (38 objetivas + 2 discursivas)",
            "sequência completa e sem números repetidos dentro de cada tipo",
            "origem PDF, SHA-256 local e páginas físicas dentro do arquivo",
            "correspondência de prova e gabarito oficial via manifesto",
            "76 letras de resposta e 4 discursivas sem alternativa",
        ],
        "limitacoes": (
            "Verificação estrutural automatizada: NÃO confirma a fidelidade do "
            "texto, tabelas ou figuras de cada questão ao PDF. Não substitui a "
            "revisão humana das 50 questões da issue #23. Hash de arquivo local "
            "não comprova sua origem HTTP."
        ),
    }
    return enriched, report


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    try:
        temporary.write_text(text, encoding="utf-8")
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def run(
    manifest: Path = DEFAULT_MANIFEST,
    raw_dir: Path = DEFAULT_RAW,
    keys: Path = DEFAULT_KEYS,
    output: Path = DEFAULT_OUTPUT,
    report_path: Path = DEFAULT_REPORT,
) -> dict:
    resolved = {p.resolve() for p in (manifest, keys, output, report_path)}
    if len(resolved) != 4 or output.resolve() == report_path.resolve():
        raise ValueError("Entradas, relatório e JSONL de saída devem ser distintos")
    if any(output.resolve() == p.resolve() or report_path.resolve() == p.resolve()
           for p in raw_dir.glob("*.pdf")):
        raise ValueError("Não sobrescrever PDFs de origem")
    enriched, report = audit_official_sources(manifest, raw_dir, keys)
    data = "".join(
        json.dumps(q.model_dump(mode="json"), ensure_ascii=False) + "\n"
        for q in enriched
    )
    _atomic_write(output, data)
    _atomic_write(report_path, json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW)
    parser.add_argument("--keys", type=Path, default=DEFAULT_KEYS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args()
    result = run(args.manifest, args.raw_dir, args.keys, args.output, args.report)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
