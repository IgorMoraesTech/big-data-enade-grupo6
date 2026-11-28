"""Associa gabaritos oficiais transcritos às questões extraídas, por fonte e versão.

Uso: python -m scripts.enrich_answers --input data/output/questoes.jsonl \
      --output data/output/questoes_com_gabarito.jsonl
Nunca infere gabarito para provas desconhecidas, discursivas ou versões não catalogadas.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from app.schema import Question
from scripts.inventory_enade import load_manifest

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_KEYS = ROOT / "data" / "gabaritos_definitivos_2023.csv"
DEFAULT_MANIFEST = ROOT / "data" / "manifest.csv"
KEY_FIELDS = ("ano", "curso", "modalidade", "caderno", "gabarito_url",
              "respostas_01_a_38")
ALLOWED = frozenset("ABCDE?X")
# '?' significa gabarito desconhecido; 'X', anulação confirmada.
# Questões discursivas permanecem com answer=None, sem falsa anulação.


def identity(row: dict) -> tuple[str, str, str, str]:
    return (str(row["ano"]).strip(),
            str(row["curso"]).strip().casefold(),
            str(row.get("modalidade") or "").strip().casefold(),
            str(row.get("caderno") or "").strip().casefold())


def load_keys(path: Path) -> dict[tuple[str, str, str, str], dict]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != KEY_FIELDS:
            raise ValueError("Colunas inválidas no arquivo de gabaritos")
        rows = list(reader)
    result = {}
    for row in rows:
        key = identity(row)
        answers = row["respostas_01_a_38"].strip().upper()
        if not key[0].isdigit() or not key[1] or key in result:
            raise ValueError(f"Identificador de gabarito inválido ou duplicado: {key}")
        if len(answers) != 38 or not set(answers) <= ALLOWED:
            raise ValueError(f"Gabarito incompleto ou código desconhecido: {key}")
        if not row["gabarito_url"].startswith("https://"):
            raise ValueError(f"URL de gabarito inválida: {key}")
        result[key] = {**row, "respostas_01_a_38": answers}
    return result


def build_proof_lookup(manifest_path: Path) -> dict[str, tuple]:
    rows = load_manifest(manifest_path)
    keys = {}
    proofs = {}
    for row in rows:
        key = identity(row)
        if row["tipo_documento"] == "gabarito":
            keys[key] = row
        elif row["tipo_documento"] == "prova":
            proofs[row["url_oficial"]] = key
    return proofs, keys


def enrich(
    questions: list[Question], manifest_path: Path, keys_path: Path
) -> tuple[list[Question], dict[str, int]]:
    proofs, answer_documents = build_proof_lookup(manifest_path)
    answer_keys = load_keys(keys_path)
    # Impede usar uma sequência de respostas do curso certo, mas do PDF errado.
    for key, record in answer_keys.items():
        doc = answer_documents.get(key)
        if doc is None or doc["url_oficial"] != record["gabarito_url"]:
            raise ValueError(f"Gabarito não corresponde à fonte do manifesto: {key}")
        if key not in proofs.values():
            raise ValueError(f"Gabarito sem prova correspondente: {key}")

    output = []
    counts: Counter[str] = Counter()
    ids = set()
    for question in questions:
        if question.id in ids:
            raise ValueError(f"Identificador de questão repetido: {question.id}")
        ids.add(question.id)
        key = proofs.get(question.source_pdf)
        if key is None:
            # Uma origem fora do manifesto nunca recebe respostas por coincidência
            # de curso, número ou ano.
            if question.answer is not None or question.annulled:
                raise ValueError("Questão fora do manifesto já contém resposta/anulação")
            output.append(question)
            counts["sem_fonte_catalogada"] += 1
            continue
        if (str(question.year), question.course.casefold()) != key[:2]:
            raise ValueError(f"Metadados não correspondem ao PDF de origem: {question.id}")
        if question.question_type == "discursive":
            if question.answer is not None or question.annulled:
                raise ValueError(f"Discursiva com resposta objetiva/anulação: {question.id}")
            output.append(question)
            counts["discursivas_sem_alternativa"] += 1
            continue
        if not 1 <= question.number <= 38:
            raise ValueError(f"Questão objetiva fora da sequência 01–38: {question.id}")
        source = answer_keys.get(key)
        if source is None:
            if question.answer is not None or question.annulled:
                raise ValueError(f"Resposta prévia não verificável: {question.id}")
            output.append(question)
            counts["gabarito_ausente"] += 1
            continue
        symbol = source["respostas_01_a_38"][question.number - 1]
        answer = symbol if symbol in "ABCDE" else None
        annulled = symbol == "X"
        if (question.answer not in (None, answer) or
                (question.annulled and not annulled)):
            raise ValueError(f"Resposta prévia conflitante: {question.id}")
        output.append(question.model_copy(update={"answer": answer, "annulled": annulled}))
        counts["anuladas" if annulled else
               "desconhecidas" if symbol == "?" else "com_gabarito"] += 1
    return output, dict(counts)


def process(input_path: Path, output_path: Path, manifest_path: Path,
            keys_path: Path) -> dict[str, int]:
    if input_path.resolve() == output_path.resolve():
        raise ValueError("Saída deve ser distinta da entrada para preservar extração original")
    records = [
        Question.model_validate_json(line)
        for line in input_path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]
    enriched, counts = enrich(records, manifest_path, keys_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temp = output_path.with_suffix(output_path.suffix + ".tmp")
    try:
        with temp.open("w", encoding="utf-8", newline="\n") as out:
            for question in enriched:
                out.write(question.model_dump_json() + "\n")
        temp.replace(output_path)
    finally:
        if temp.exists():
            temp.unlink()
    return {"questoes": len(enriched), **counts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path,
                        default=ROOT / "data/output/questoes.jsonl")
    parser.add_argument("--output", type=Path,
                        default=ROOT / "data/output/questoes_com_gabarito.jsonl")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--keys", type=Path, default=DEFAULT_KEYS)
    args = parser.parse_args()
    print(json.dumps(process(args.input, args.output, args.manifest, args.keys),
                     ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
