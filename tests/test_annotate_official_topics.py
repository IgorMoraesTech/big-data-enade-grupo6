"""Cenários fail-closed do catálogo de temas conferidos em PDFs oficiais."""
from copy import deepcopy
from pathlib import Path

import pytest

from app.schema import Question
from scripts import annotate_official_topics as topics

URL = "https://riep.inep.gov.br/bitstreams/c54c9655-3ffe-4b4d-a5cc-dc02785b7af5/download"


def sample(number, page, text):
    return Question(
        id="synthetic-verified-topic-id-" + str(number),
        year=2023, area="Saúde", course="Enfermagem", section="FG",
        number=number, question_type="objective", statement=text,
        context="Contexto original permanece.", alternatives={
            "A": "Sim", "B": "Não", "C": "Talvez", "D": "Outro", "E": "Fim",
        }, answer="B", annulled=False, competencies=[],
        knowledge_objects=[], source_pdf=URL, source_pages=[page],
    )


def fixtures():
    return [
        sample(1, 3, "A fome e a insegurança alimentar são problemas sociais."),
        sample(2, 4, "Acerca do saneamento básico no Brasil, avalie."),
        sample(3, 5, "O gráfico apresenta vacinação infantil."),
    ]


def rows():
    return topics.read_curated(topics.CURATED)


def test_official_catalog_has_exactly_three_visually_checked_records():
    catalog = rows()
    assert len(catalog) == 3
    assert {row["numero"] for row in catalog} == {"1", "2", "3"}
    assert [row["pagina_pdf"] for row in catalog] == ["3", "4", "5"]
    assert all(row["source_pdf"] == URL for row in catalog)
    assert all(row["origem_da_revisao"].startswith("conferencia_visual_")
               for row in catalog)


def test_apply_keeps_other_fields_and_never_infers_competencies():
    original = fixtures()
    extra = sample(4, 6, "Outra questão sem tema.")
    enriched, report = topics.apply(original + [extra], rows())
    assert [q.knowledge_objects for q in enriched] == [
        ["Segurança alimentar"], ["Saneamento básico"], ["Vacinação infantil"], [],
    ]
    assert all(q.competencies == [] for q in enriched)
    assert all(
        a.model_copy(update={"knowledge_objects": b.knowledge_objects}) == b
        for a, b in zip(original + [extra], enriched)
    )
    assert report["associacoes_validadas"] == 3
    assert report["competencias_inferidas"] == 0


def test_idempotent_and_preserves_existing_manual_topics():
    base = fixtures()
    base[0] = base[0].model_copy(update={"knowledge_objects": ["Alimentação"]})
    once, _ = topics.apply(base, rows())
    twice, _ = topics.apply(once, rows())
    assert once == twice
    assert once[0].knowledge_objects == ["Alimentação", "Segurança alimentar"]


@pytest.mark.parametrize("change,value,expected", [
    ("year", 2024, "Questão-alvo ausente"),
    ("course", "Fisioterapia", "Questão-alvo ausente"),
    ("source_pdf", "https://example.com/prova.pdf", "PDF de origem divergente"),
    ("source_pages", [4], "Página de origem divergente"),
    ("statement", "Texto sem assunto reconhecível.", "Trecho esperado não consta"),
])
def test_missing_or_mismatched_origin_is_refused(change, value, expected):
    questions = fixtures()
    questions[0] = questions[0].model_copy(update={change: value})
    with pytest.raises(ValueError, match=expected):
        topics.apply(questions, rows())


def test_duplicate_question_or_topic_is_refused():
    questions = fixtures()
    with pytest.raises(ValueError, match="duplicada"):
        topics.apply([*questions, questions[0]], rows())
    catalog = rows()
    with pytest.raises(ValueError, match="duplicada"):
        topics.apply(questions, [*catalog, deepcopy(catalog[0])])


def test_empty_or_unexpected_catalog_is_refused(tmp_path: Path):
    bad = tmp_path / "missing.csv"
    bad.write_text("ano,curso\n2023,Enfermagem\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Colunas"):
        topics.read_curated(bad)


def test_cli_does_not_overwrite_input_on_failure(tmp_path: Path):
    import json
    source = tmp_path / "records.jsonl"
    source.write_text(fixtures()[0].model_dump_json() + "\n", encoding="utf-8")
    target = tmp_path / "processed.jsonl"
    with pytest.raises(ValueError, match="Questão-alvo ausente"):
        topics.main(["--input", str(source), "--output", str(target)])
    assert not target.exists()
    with pytest.raises(SystemExit):
        topics.main(["--input", str(source), "--output", str(source)])


def test_cli_round_trip_and_report(tmp_path: Path):
    source = tmp_path / "records.jsonl"
    destination = tmp_path / "processed.jsonl"
    report = tmp_path / "report.json"
    source.write_text("".join(q.model_dump_json() + "\n" for q in fixtures()),
                      encoding="utf-8")
    topics.main(["--input", str(source), "--output", str(destination),
                 "--report", str(report)])
    encoded = destination.read_text(encoding="utf-8")
    restored = [Question.model_validate_json(line) for line in encoded.splitlines()]
    assert len(restored) == 3
    assert restored[2].knowledge_objects == ["Vacinação infantil"]
    assert "3" in report.read_text(encoding="utf-8")
