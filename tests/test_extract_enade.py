import csv
import json

import fitz

from app.schema import Question
from scripts.extract_enade import extract_manifest, write_jsonl


def test_manifest_extraction_uses_official_url_and_validates_jsonl(tmp_path):
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    pdf_path = raw_dir / "prova.pdf"

    doc = fitz.open()
    page = doc.new_page()
    page.insert_text(
        (50, 60),
        "FORMAÇÃO GERAL\nQUESTÃO DISCURSIVA 01\n"
        "Texto-base.\nA partir do texto, explique a situação.",
    )
    page = doc.new_page()
    page.insert_text(
        (50, 60),
        "QUESTÃO 01\nEnunciado objetivo.\n"
        "A opção A\nB opção B\nC opção C\nD opção D\nE opção E",
    )
    doc.save(pdf_path)
    doc.close()

    manifest = tmp_path / "manifest.csv"
    with manifest.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=[
            "ano", "curso", "area", "tipo_documento", "formato",
            "url_oficial", "nome_arquivo", "status_link", "status_local",
        ])
        writer.writeheader()
        writer.writerow({
            "ano": 2023,
            "curso": "Curso teste",
            "area": "Área teste",
            "tipo_documento": "prova",
            "formato": "pdf",
            "url_oficial": "https://riep.inep.gov.br/bitstreams/test/download",
            "nome_arquivo": "prova.pdf",
            "status_link": "disponivel",
            "status_local": "baixado",
        })
        writer.writerow({
            "ano": 2023,
            "curso": "Curso teste",
            "area": "Área teste",
            "tipo_documento": "gabarito",
            "formato": "pdf",
            "url_oficial": "https://example.invalid/gabarito.pdf",
            "nome_arquivo": "gabarito.pdf",
            "status_link": "disponivel",
            "status_local": "baixado",
        })

    questions, proofs = extract_manifest(manifest, raw_dir)
    output = tmp_path / "output" / "questoes.jsonl"
    write_jsonl(output, questions)
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]

    assert len(proofs) == 1
    assert len(rows) == 2
    assert {row["question_type"] for row in rows} == {"objective", "discursive"}
    assert all(row["source_pdf"] == "https://riep.inep.gov.br/bitstreams/test/download" for row in rows)
    assert all(Question.model_validate(row) for row in rows)
