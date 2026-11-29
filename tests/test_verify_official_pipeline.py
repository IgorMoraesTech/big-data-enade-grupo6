"""Validação automatizada de integração: PDFs de teste, NÃO provas oficiais.

Os PDFs reais só são usados em execução manual com arquivos em data/raw;
estes testes não substituem a auditoria humana de 50 questões (#23).
"""
import csv
import json
from pathlib import Path

import fitz
import pytest

from app.schema import Question
from scripts import verify_official_pipeline as pipeline
from scripts.inventory_enade import FIELDS


def sample(tmp_path, monkeypatch):
    raw = tmp_path / "raw"
    raw.mkdir()
    manifest = tmp_path / "manifest.csv"
    keys = tmp_path / "gabaritos.csv"
    rows, key_rows, extracted, proofs = [], [], [], []
    for course in pipeline.COURSES:
        slug = "enfermagem" if course == "Enfermagem" else "fisioterapia"
        path = raw / f"2023_PV_{slug}.pdf"
        document = fitz.open()
        document.new_page().insert_text((30, 60), "PDF ficticio de teste")
        document.new_page().insert_text((30, 60), "Outra pagina ficticia")
        document.save(path)
        document.close()
        url = f"https://riep.inep.gov.br/{slug}/prova.pdf"
        answer_url = f"https://riep.inep.gov.br/{slug}/gabarito.pdf"
        base = dict(ano="2023", curso=course, area="Saúde", formato="pdf",
                    status_link="disponivel", status_local="baixado",
                    modalidade="", caderno="")
        proof = dict(base, tipo_documento="prova", url_oficial=url,
                     nome_arquivo=path.name)
        rows.extend([proof, dict(base, tipo_documento="gabarito",
                                url_oficial=answer_url,
                                nome_arquivo=f"2023_GB_{slug}.pdf")])
        proofs.append((proof, path, url))
        key_rows.append({
            "ano": "2023", "curso": course, "modalidade": "", "caderno": "",
            "gabarito_url": answer_url, "respostas_01_a_38": "ABCDE" * 7 + "ABC",
        })
        for kind, numbers in (("objective", range(1, 39)),
                              ("discursive", (1, 2))):
            for number in numbers:
                extracted.append(Question(
                    id=f"ena-2023-{slug}-{kind}-{number:02d}",
                    year=2023, course=course, area="Saúde",
                    section="FG" if number <= 9 else "CE", number=number,
                    question_type=kind, statement="Texto fictício, não revisado",
                    alternatives={c: c for c in "ABCDE"} if kind == "objective" else {},
                    source_pdf=url, source_pages=[1],
                ))
    with manifest.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    with keys.open("w", encoding="utf-8", newline="") as file:
        fields = ("ano", "curso", "modalidade", "caderno",
                  "gabarito_url", "respostas_01_a_38")
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(key_rows)
    monkeypatch.setattr(pipeline, "extract_manifest",
                        lambda *_a, **_kw: (extracted, proofs))
    return manifest, raw, keys, extracted


def test_integrates_80_questions_with_official_key_format(tmp_path, monkeypatch):
    manifest, raw, keys, _ = sample(tmp_path, monkeypatch)
    output = tmp_path / "out" / "questions.jsonl"
    report = tmp_path / "out" / "audit.json"
    result = pipeline.run(manifest, raw, keys, output, report)
    assert result["status"] == "auditoria_automatica_aprovada_sem_revisao_humana"
    assert result["questoes_estruturadas"] == 80
    assert result["objetivas_com_gabarito"] == 76
    assert result["questoes_revisadas_manualmente"] == 0
    assert set(result["fontes"]) == {"Enfermagem", "Fisioterapia"}
    assert all(len(x["sha256_local"]) == 64 for x in result["fontes"].values())
    written = [Question.model_validate_json(line) for line in
               output.read_text(encoding="utf-8").splitlines()]
    assert len(written) == 80
    assert sum(q.answer in "ABCDE" for q in written if q.answer) == 76
    assert all(q.answer is None for q in written
               if q.question_type == "discursive")
    assert json.loads(report.read_text(encoding="utf-8")) == result


def test_rejects_incorrect_question_pdf_page_without_writing_files(tmp_path, monkeypatch):
    manifest, raw, keys, records = sample(tmp_path, monkeypatch)
    records[0] = records[0].model_copy(update={"source_pages": [3]})
    output, report = tmp_path / "out.jsonl", tmp_path / "report.json"
    with pytest.raises(ValueError, match="Página física"):
        pipeline.run(manifest, raw, keys, output, report)
    assert not output.exists()
    assert not report.exists()


def test_rejects_missing_objective_number_without_writing_files(tmp_path, monkeypatch):
    manifest, raw, keys, records = sample(tmp_path, monkeypatch)
    records.pop(0)
    with pytest.raises(ValueError, match="Extração incompleta"):
        pipeline.run(manifest, raw, keys,
                     tmp_path / "out.jsonl", tmp_path / "report.json")


def test_rejects_duplicate_number_even_with_distinct_ids(tmp_path, monkeypatch):
    manifest, raw, keys, records = sample(tmp_path, monkeypatch)
    records[1] = records[1].model_copy(update={"number": 1})
    with pytest.raises(ValueError, match="Sequência incorreta"):
        pipeline.audit_official_sources(manifest, raw, keys)


def test_rejects_wrong_pdf_source(tmp_path, monkeypatch):
    manifest, raw, keys, records = sample(tmp_path, monkeypatch)
    records[0] = records[0].model_copy(
        update={"source_pdf": "https://example.org/prova-alheia.pdf"}
    )
    with pytest.raises(ValueError, match="Origem divergente"):
        pipeline.audit_official_sources(manifest, raw, keys)


def test_missing_answer_key_cannot_masquerade_as_success(tmp_path, monkeypatch):
    manifest, raw, keys, _ = sample(tmp_path, monkeypatch)
    with keys.open("w", encoding="utf-8", newline="") as file:
        file.write("ano,curso,modalidade,caderno,gabarito_url,respostas_01_a_38\n")
    with pytest.raises(ValueError, match="Gabarito incompleto"):
        pipeline.audit_official_sources(manifest, raw, keys)


def test_never_overwrites_inputs(tmp_path, monkeypatch):
    manifest, raw, keys, _ = sample(tmp_path, monkeypatch)
    with pytest.raises(ValueError, match="distintos"):
        pipeline.run(manifest, raw, keys, manifest, tmp_path / "report.json")
