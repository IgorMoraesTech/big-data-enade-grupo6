"""Regressões para as cinco discrepâncias documentadas na revisão de Álvaro."""
import copy
import json

import pytest

from app.schema import Question
from scripts import repair_reviewed_2023 as repair


def record(rule):
    if rule.restore_assertion_connector:
        before = (
            "As asserções I e II são proposições falsas.\n\n"
            "Foto: FAO/Anatolii Stepanov. Colheita de trigo perto da vila "
            "de Krasne, na Ucrânia.\nPORQUE"
        )
        statement = (
            "Considerando as asserções, avalie.\n"
            "I. A primeira proposição afirma algo.\n"
            "II. A segunda proposição afirma outra coisa.\n"
            "A respeito dessas asserções, assinale."
        )
    elif rule.course == "Fisioterapia" and rule.number == 3:
        before = (
            "Houve aumento da cobertura, conforme indicado no gráfi co.\n"
            "Meta de vacinação\nImunizante\nBCG 90% 95% 86,24"
        )
        statement = "Considerando informações da vacinação, assinale."
    elif rule.course == "Enfermagem":
        before = (
            "A avaliação a ser realizada após 15 dias.\n"
            "ACOMPANHANDO O CRESCIMENTO\nWorld Health Organization\n29 10 3 -3"
        )
        statement = "Considerando dados de crescimento e IMC, assinale."
    else:
        before = (
            "II e III.\nMúsculo denervado\n"
            "Dor Aguda Aδ\nMilissegundos\nDuração do pulso"
        )
        statement = "Com base no gráfico de estimulação, assinale."
    return Question(
        id=f"test-reviewed-{rule.course}-{rule.number}-2023", year=2023,
        area="Saúde", course=rule.course,
        section="FG" if rule.number < 10 else "CE",
        number=rule.number, question_type="objective",
        statement=statement, context="Contexto anterior.",
        alternatives={"A": "opção A", "B": "opção B", "C": "opção C",
                      "D": "opção D", "E": before},
        answer="A", annulled=False, competencies=[], knowledge_objects=[],
        source_pdf=repair.PROOFS[rule.course], source_pages=[rule.page],
    )


def corpus():
    return [record(rule) for rule in repair.REPAIRS]


def test_five_reviewed_cases_cleaned_without_changing_answers_or_ids():
    originals = corpus()
    corrected, report = repair.apply(originals)
    assert report["total_preservado"] == 5
    assert report["questoes_modificadas"] == 5
    assert len(corrected) == 5
    for old, new, rule in zip(originals, corrected, repair.REPAIRS):
        assert new.id == old.id
        assert new.answer == old.answer
        assert new.source_pdf == old.source_pdf
        assert new.source_pages == old.source_pages
        assert new.alternatives["A"] == old.alternatives["A"]
        assert new.alternatives["E"] != old.alternatives["E"]
        assert len(new.alternatives["E"]) < len(old.alternatives["E"])
        if rule.restore_assertion_connector:
            assert "\nPORQUE\nII." in new.statement
            assert "Foto: FAO/Anatolii Stepanov" in new.context
            assert "PORQUE" not in new.alternatives["E"]
        else:
            assert "Gráfico original não integralmente convertido" in new.context


def test_idempotent_and_preserves_unrelated_questions():
    original = corpus()
    extra = record(repair.REPAIRS[0]).model_copy(update={
        "id": "unrelated-question-2023", "number": 2,
    })
    once, _ = repair.apply([*original, extra])
    twice, report = repair.apply(once)
    assert twice == once
    assert report["questoes_modificadas"] == 0
    assert twice[-1] == extra


@pytest.mark.parametrize("field,new_value,pattern", [
    ("source_pdf", "https://example.org/not-official.pdf", "exatamente uma"),
    ("source_pages", [6], "Página divergente"),
    ("year", 2022, "exatamente uma"),
])
def test_invalid_provenance_is_rejected(field, new_value, pattern):
    questions = corpus()
    questions[0] = questions[0].model_copy(update={field: new_value})
    with pytest.raises(ValueError, match=pattern):
        repair.apply(questions)


def test_unrelated_e_suffix_cannot_be_deleted():
    questions = corpus()
    wrong = questions[3].model_copy(update={
        "alternatives": {
            **questions[3].alternatives,
            "E": "A avaliação a ser realizada após 15 dias.\n"
                 "Outra informação clínica importante sem relação com a figura.",
        },
    })
    questions[3] = wrong
    with pytest.raises(ValueError, match="Cauda de alternativa E"):
        repair.apply(questions)


def test_missing_connector_or_statement_boundaries_rejected():
    questions = corpus()
    questions[0] = questions[0].model_copy(update={
        "statement": "Um enunciado sem marcador para a afirmação dois.",
    })
    with pytest.raises(ValueError, match="Afirmação II"):
        repair.apply(questions)


def test_cli_atomic_output_and_provenance_report(tmp_path):
    input_path = tmp_path / "in.jsonl"
    output_path = tmp_path / "out.jsonl"
    report_path = tmp_path / "report.json"
    originals = corpus()
    input_path.write_text(
        "".join(q.model_dump_json() + "\n" for q in originals), encoding="utf-8"
    )
    repair.main(["--input", str(input_path), "--output", str(output_path),
                 "--report", str(report_path)])
    assert len(output_path.read_text(encoding="utf-8").splitlines()) == 5
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["questoes_modificadas"] == 5
    with pytest.raises(SystemExit):
        repair.main(["--input", str(input_path), "--output", str(input_path)])
