"""Regressão de vínculo de gabaritos oficiais, variante e anulação.

As questões simuladas servem para testar o vínculo sem afirmar que sua extração
textual foi revisada. As sequências de gabaritos de 2023 vêm do INEP.
"""
import csv
from pathlib import Path

import pytest

from app.schema import Question
from scripts.enrich_answers import (
    DEFAULT_KEYS, DEFAULT_MANIFEST, enrich, load_keys, process,
)
from scripts.inventory_enade import FIELDS


def question(url, course="Enfermagem", number=1, kind="objective", year=2023):
    return Question(
        id=f"q-{course}-{number}-{kind}-{url[-10:]}",
        year=year, area="Saúde", course=course,
        section="FG" if number <= 9 else "CE", number=number,
        question_type=kind, statement="Enunciado fictício para teste",
        alternatives={"A": "a", "B": "b", "C": "c", "D": "d", "E": "e"}
        if kind == "objective" else {},
        source_pdf=url, source_pages=[6],
    )


def official_urls():
    with DEFAULT_MANIFEST.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    return {
        row["curso"]: row["url_oficial"]
        for row in rows if row["tipo_documento"] == "prova"
    }


def test_official_2023_answers_match_published_definitive_key():
    keys = load_keys(DEFAULT_KEYS)
    assert len(keys) == 2
    rows = {key[1]: entry["respostas_01_a_38"] for key, entry in keys.items()}
    assert len(rows["enfermagem"]) == len(rows["fisioterapia"]) == 38
    assert rows["enfermagem"][0:9] == rows["fisioterapia"][0:9] == "DDBAECABE"
    assert rows["enfermagem"][14] == "A"  # Enfermagem questão 15
    assert rows["fisioterapia"][33] == "D"  # Fisioterapia questão 34
    assert rows["enfermagem"][37] == rows["fisioterapia"][37] == "B"


def test_attaches_all_76_objective_answers_and_leaves_discursive_unknown():
    urls = official_urls()
    questions = [
        question(urls[course], course, number)
        for course in sorted(urls) for number in range(1, 39)
    ] + [
        question(urls[course], course, number, kind="discursive")
        for course in sorted(urls) for number in (1, 2)
    ]
    result, counts = enrich(questions, DEFAULT_MANIFEST, DEFAULT_KEYS)
    assert len(result) == 80
    assert counts == {"com_gabarito": 76, "discursivas_sem_alternativa": 4}
    assert all(q.answer is None and not q.annulled
               for q in result if q.question_type == "discursive")
    assert all(q.answer in "ABCDE" and not q.annulled
               for q in result if q.question_type == "objective")
    assert next(q for q in result if q.course == "Fisioterapia" and q.number == 34).answer == "D"


def test_unknown_source_is_not_matched_by_course_and_number():
    fake = question("https://example.org/outra-versao.pdf")
    result, counts = enrich([fake], DEFAULT_MANIFEST, DEFAULT_KEYS)
    assert result[0].answer is None
    assert counts == {"sem_fonte_catalogada": 1}


def test_rejects_question_metadata_inconsistent_with_source():
    urls = official_urls()
    swapped = question(urls["Fisioterapia"], "Enfermagem")
    with pytest.raises(ValueError, match="Metadados não correspondem"):
        enrich([swapped], DEFAULT_MANIFEST, DEFAULT_KEYS)


def test_conflicting_existing_answer_is_not_overwritten():
    urls = official_urls()
    q = question(urls["Enfermagem"]).model_copy(update={"answer": "A"})
    with pytest.raises(ValueError, match="conflitante"):
        enrich([q], DEFAULT_MANIFEST, DEFAULT_KEYS)


def test_duplicate_question_id_is_rejected():
    q = question(official_urls()["Enfermagem"])
    with pytest.raises(ValueError, match="repetido"):
        enrich([q, q], DEFAULT_MANIFEST, DEFAULT_KEYS)


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def test_annulled_and_unknown_are_distinct_and_version_specific(tmp_path):
    url_1 = "https://inep.gov.br/prova-ver-1.pdf"
    url_2 = "https://inep.gov.br/prova-ver-2.pdf"
    rows = []
    keys = []
    for version, url in (("1", url_1), ("2", url_2)):
        key_url = f"https://inep.gov.br/gabarito-{version}.pdf"
        for kind, source in (("prova", url), ("gabarito", key_url)):
            rows.append(dict(ano="2025", curso="Curso Teste", area="Saúde",
                             tipo_documento=kind, formato="pdf",
                             url_oficial=source, nome_arquivo=f"{kind}_{version}.pdf",
                             status_link="disponivel", status_local="nao_baixado",
                             modalidade="bacharelado", caderno=version))
        answer_sequence = ("X?" + "A" * 36) if version == "1" else "BC" + "A" * 36
        keys.append(dict(ano="2025", curso="Curso Teste",
                         modalidade="bacharelado", caderno=version,
                         gabarito_url=key_url, respostas_01_a_38=answer_sequence))
    manifest = tmp_path / "manifest.csv"
    key_file = tmp_path / "keys.csv"
    write_csv(manifest, FIELDS, rows)
    write_csv(key_file, ("ano", "curso", "modalidade", "caderno",
                         "gabarito_url", "respostas_01_a_38"), keys)
    qs = [question(url_1, "Curso Teste", n, year=2025) for n in (1, 2)]
    qs += [question(url_2, "Curso Teste", n, year=2025) for n in (1, 2)]
    result, counts = enrich(qs, manifest, key_file)
    assert [q.answer for q in result] == [None, None, "B", "C"]
    assert [q.annulled for q in result] == [True, False, False, False]
    assert counts == {"anuladas": 1, "desconhecidas": 1, "com_gabarito": 2}


def test_missing_answer_key_keeps_unknown(tmp_path):
    urls = official_urls()
    keys = tmp_path / "keys.csv"
    keys.write_text("ano,curso,modalidade,caderno,gabarito_url,respostas_01_a_38\n",
                    encoding="utf-8")
    result, counts = enrich([question(urls["Enfermagem"])], DEFAULT_MANIFEST, keys)
    assert result[0].answer is None
    assert counts == {"gabarito_ausente": 1}


def test_wrong_answer_key_url_and_length_are_rejected(tmp_path):
    original = load_keys(DEFAULT_KEYS)
    row = next(iter(original.values())).copy()
    keys = tmp_path / "keys.csv"
    row["gabarito_url"] = "https://example.org/outro-gabarito.pdf"
    write_csv(keys, ("ano", "curso", "modalidade", "caderno",
                     "gabarito_url", "respostas_01_a_38"), [row])
    with pytest.raises(ValueError, match="não corresponde"):
        enrich([question(official_urls()["Enfermagem"])], DEFAULT_MANIFEST, keys)
    row["respostas_01_a_38"] = "ABC"
    write_csv(keys, ("ano", "curso", "modalidade", "caderno",
                     "gabarito_url", "respostas_01_a_38"), [row])
    with pytest.raises(ValueError, match="incompleto"):
        load_keys(keys)


def test_output_is_atomic_and_source_is_unchanged(tmp_path):
    url = official_urls()["Enfermagem"]
    source = tmp_path / "input.jsonl"
    output = tmp_path / "output.jsonl"
    source.write_text(question(url).model_dump_json() + "\n", encoding="utf-8")
    original = source.read_bytes()
    summary = process(source, output, DEFAULT_MANIFEST, DEFAULT_KEYS)
    assert summary == {"questoes": 1, "com_gabarito": 1}
    assert Question.model_validate_json(output.read_text()).answer == "D"
    assert source.read_bytes() == original
    with pytest.raises(ValueError, match="distinta"):
        process(source, source, DEFAULT_MANIFEST, DEFAULT_KEYS)
