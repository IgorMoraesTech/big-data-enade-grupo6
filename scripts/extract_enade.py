"""Extrai e valida questões das provas ENADE listadas no manifesto."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from app.schema import Question
from scripts.extract_pdf import extract

ROOT = Path(__file__).resolve().parents[1]


def load_proofs(manifest_path: Path, raw_dir: Path, courses: list[str] | None = None):
    with manifest_path.open("r", encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    selected = []
    allowed = {course.casefold() for course in courses or []}
    for row in rows:
        if row.get("tipo_documento", "").strip().casefold() != "prova":
            continue
        course = row.get("curso", "").strip()
        if allowed and course.casefold() not in allowed:
            continue
        filename = row.get("nome_arquivo", "").strip()
        source_url = row.get("url_oficial", "").strip()
        if not filename or not source_url:
            raise ValueError(f"Registro de prova sem arquivo ou URL oficial: {row}")
        pdf_path = raw_dir / filename
        if not pdf_path.is_file():
            raise FileNotFoundError(f"PDF não encontrado: {pdf_path}")
        selected.append((row, pdf_path, source_url))
    if not selected:
        raise ValueError("Nenhuma prova disponível foi encontrada no manifesto.")
    return selected


def extract_manifest(manifest_path: Path, raw_dir: Path, courses: list[str] | None = None):
    questions = []
    proofs = load_proofs(manifest_path, raw_dir, courses)
    for row, pdf_path, source_url in proofs:
        questions.extend(extract(
            str(pdf_path), source_url, int(row["ano"]), row["curso"], row["area"],
            section="auto", strict=True,
        ))
    ids = [question.id for question in questions]
    if len(ids) != len(set(ids)):
        raise ValueError("Foram encontrados identificadores duplicados na extração.")
    for question in questions:
        Question.model_validate_json(question.model_dump_json())
    return questions, proofs


def write_jsonl(path: Path, questions: list[Question]):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as stream:
        for question in questions:
            line = json.dumps(question.model_dump(mode="json"), ensure_ascii=False)
            Question.model_validate_json(line)
            stream.write(line + "\n")
    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "manifest.csv")
    parser.add_argument("--raw-dir", type=Path, default=ROOT / "data" / "raw")
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "output" / "questoes.jsonl")
    parser.add_argument("--course", action="append", dest="courses")
    args = parser.parse_args()

    questions, proofs = extract_manifest(args.manifest, args.raw_dir, args.courses)
    write_jsonl(args.output, questions)

    by_course = defaultdict(Counter)
    for question in questions:
        by_course[question.course][question.question_type] += 1
    summary = {
        "provas_processadas": len(proofs),
        "questoes_total": len(questions),
        "objetivas": sum(q.question_type == "objective" for q in questions),
        "discursivas": sum(q.question_type == "discursive" for q in questions),
        "por_curso": {
            course: {
                "total": counts["objective"] + counts["discursive"],
                "objetivas": counts["objective"],
                "discursivas": counts["discursive"],
            }
            for course, counts in sorted(by_course.items())
        },
        "saida": str(args.output),
        "validacao_schema": "todas as linhas aprovadas por Question.model_validate_json",
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
