"""Testes com questões sintéticas do pós-processador de uma figura real revisada."""
import hashlib
import json
import sys

import pytest

from app.schema import Question
from scripts import apply_curated_visual as media


def question(*, course="Enfermagem", number=3, pages=None, source=None,
             alternative=None, answer=None):
    return Question(
        id="visual-2023-valid-id-" + course + str(number),
        year=2023, course=course, area="Saúde",
        section="FG", number=number, question_type="objective",
        statement="Considerando texto e gráfico, assinale a opção correta.",
        context="Texto original do caso.",
        alternatives={
            "A": "Alternativa A.", "B": "Alternativa B.",
            "C": "Alternativa C.", "D": "Alternativa D.",
            "E": alternative if alternative is not None else
                "A vacinação aumentou, conforme indicado no gráfico.\n"
                "Meta de vacinação\nImunizante BCG 90% e 65,93",
        },
        answer=answer, annulled=False,
        source_pdf=source or sorted(media.PROOF_URLS)[-1],
        source_pages=pages or [5],
    )


def markdown():
    return media.CURATED.read_text(encoding="utf-8")


def test_real_source_chart_is_structurally_valid():
    content = markdown()
    media.validate_markdown(content)
    assert "| BCG | 90% | 97,98 | 99,72 | 86,67 | 74,03 | 65,93 |" in content
    assert "| Tetraviral (SRC+VZ) | 95% | 35,44 | 33,26 | 34,24 | 20,71 | 5,70 |" in content
    assert "questão 03" in content and "page=5" in content


def test_only_target_question_gets_table_and_spurious_option_e_tail_is_cleaned():
    selected = question(answer="B")
    nonmatching = question(course="Fisioterapia", number=3)
    updated, report = media.apply([selected, nonmatching], markdown())
    assert report["registros_atingidos"] == 1
    assert report["fragmento_grafico_removido_de_alternativa_e"] is True
    assert updated[0].alternatives["E"] == "A vacinação aumentou, conforme indicado no gráfico."
    assert updated[0].context.count("**Gráfico da questão 03") == 1
    assert "| Hepatite A | 95%" in updated[0].context
    assert updated[0].id == selected.id
    assert updated[0].answer == "B"
    assert updated[0].source_pages == [5]
    assert updated[1] == nonmatching


@pytest.mark.parametrize("ending", [
    "gráfico.", "gráfi co.", "gráfi\nco.", "grá f i co.", "grafico.",
])
def test_recognizes_pdf_glyph_word_spacing_without_touching_other_answers(ending):
    raw_e = ("A pandemia de Covid-19, ao ampliar a conscientização da população "
             "sobre a necessidade de manter alto índice vacinal para evitar "
             "o reaparecimento de doenças infectocontagiosas, contribuiu para "
             "o aumento da cobertura vacinal contra outras doenças, conforme "
             "indicado no " + ending + "\nMeta de vacinação\nBCG 90%")
    q = question(alternative=raw_e)
    fixed, report = media.apply([q], markdown())
    assert fixed[0].alternatives["E"] == raw_e.split("\nMeta de vacinação")[0]
    assert fixed[0].alternatives["A"] == q.alternatives["A"]
    assert fixed[0].statement == q.statement
    assert report["fragmento_grafico_removido_de_alternativa_e"]


def test_running_twice_is_idempotent_and_preserves_other_fields():
    initial, _ = media.apply([question()], markdown())
    repeated, result = media.apply(initial, markdown())
    assert repeated == initial
    assert result["fragmento_grafico_removido_de_alternativa_e"] is False


def test_no_append_to_different_year_course_or_pdf_source():
    wrong = question(source="https://example.org/not-the-official-proof.pdf")
    with pytest.raises(ValueError, match="exatamente uma questão-alvo"):
        media.apply([wrong], markdown())


@pytest.mark.parametrize("changes,expected", [
    ({"source_pages": [6]}, "página física 5"),
    ({"answer": "C"}, "Gabarito inconsistente"),
    ({"alternatives": {"E": "Texto diverso sem fechamento de gráfico."}}, "Alternativa E mudou"),
    ({"alternatives": {"E": "Termina conforme indicado no gráfico.\nOutra conclusão independente."}},
     "não se parece com o gráfico"),
])
def test_fails_closed_in_unsafe_cases(changes, expected):
    q = question().model_copy(update=changes)
    with pytest.raises(ValueError, match=expected):
        media.apply([q], markdown())


def test_duplicate_question_is_rejected():
    q = question()
    with pytest.raises(ValueError, match="exatamente uma questão-alvo"):
        media.apply([q, q], markdown())


def test_invalid_table_cannot_be_published():
    with pytest.raises(ValueError, match="Tabela deve conter"):
        media.apply([question()], markdown().replace("| Hepatite A |", "| H-A |").split("| H-A |")[0])


def test_cli_rejects_wrong_pdf_hash_before_writing(monkeypatch, tmp_path):
    input_path = tmp_path / "input.jsonl"
    output_path = tmp_path / "output.jsonl"
    pdf = tmp_path / "fake.pdf"
    input_path.write_text(question().model_dump_json() + "\n", encoding="utf-8")
    pdf.write_bytes(b"PDF ficticio")
    monkeypatch.setattr(sys, "argv", [
        "apply_curated_visual", "--input", str(input_path),
        "--output", str(output_path), "--pdf", str(pdf),
    ])
    with pytest.raises(ValueError, match="SHA-256"):
        media.main()
    assert not output_path.exists()


def test_cli_atomic_output_and_report_with_fixture_pdf(monkeypatch, tmp_path):
    input_path = tmp_path / "input.jsonl"
    output_path = tmp_path / "output.jsonl"
    report_path = tmp_path / "report.json"
    pdf = tmp_path / "fixture.pdf"
    pdf.write_bytes(b"arquivo ficticio usado apenas para testar SHA-256")
    monkeypatch.setattr(media, "EXPECTED_SHA256", hashlib.sha256(pdf.read_bytes()).hexdigest())
    original = question().model_dump_json() + "\n"
    input_path.write_text(original, encoding="utf-8")
    monkeypatch.setattr(sys, "argv", [
        "apply_curated_visual", "--input", str(input_path),
        "--output", str(output_path), "--pdf", str(pdf),
        "--report", str(report_path),
    ])
    media.main()
    assert input_path.read_text(encoding="utf-8") == original
    saved = [Question.model_validate_json(s) for s in output_path.read_text(
        encoding="utf-8").splitlines()]
    assert len(saved) == 1 and "| BCG | 90%" in saved[0].context
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["status"] == "transcricao_manual_local_aplicada"
    assert report["registros_atingidos"] == 1
