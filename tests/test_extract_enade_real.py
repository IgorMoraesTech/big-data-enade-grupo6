from pathlib import Path

import pytest

from app.schema import Question
from scripts.extract_enade import extract_manifest

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "manifest.csv"
RAW_DIR = ROOT / "data" / "raw"
REQUIRED_PDFS = ("2023_PV_enfermagem.pdf", "2023_PV_fisioterapia.pdf")


@pytest.mark.skipif(
    not all((RAW_DIR / filename).is_file() for filename in REQUIRED_PDFS),
    reason="Provas oficiais não estão disponíveis neste ambiente",
)
def test_extracts_and_validates_two_official_2023_proofs():
    questions, proofs = extract_manifest(
        MANIFEST, RAW_DIR, ["Enfermagem", "Fisioterapia"]
    )

    assert len(proofs) == 2
    assert len(questions) == 80
    for course in ("Enfermagem", "Fisioterapia"):
        course_questions = [q for q in questions if q.course == course]
        assert len(course_questions) == 40
        assert sum(q.question_type == "objective" for q in course_questions) == 38
        assert sum(q.question_type == "discursive" for q in course_questions) == 2
        assert all(q.source_pdf.startswith("https://riep.inep.gov.br/") for q in course_questions)
        assert all(q.source_pages and min(q.source_pages) >= 1 for q in course_questions)
        assert all(Question.model_validate_json(q.model_dump_json()) for q in course_questions)

        q4 = next(q for q in course_questions if q.number == 4 and q.question_type == "objective")
        d1 = next(q for q in course_questions if q.number == 1 and q.question_type == "discursive")
        d2 = next(q for q in course_questions if q.number == 2 and q.question_type == "discursive")
        q9 = next(q for q in course_questions if q.number == 9 and q.question_type == "objective")
        q2 = next(q for q in course_questions if q.number == 2 and q.question_type == "objective")
        assert q4.source_pages == [6]
        assert d1.source_pages == [2]
        assert d2.source_pages == [12]
        assert q9.source_pages == [11]
        assert q2.context and "Acerca do saneamento básico" not in q2.context
        assert "Acerca do saneamento básico" in q2.statement
        assert "I." in q2.statement and "IV." in q2.statement
        assert "Enfermagem" not in q2.alternatives["E"]
        assert "Fisioterapia" not in q2.alternatives["E"]

    physio_q34 = next(
        q for q in questions
        if q.course == "Fisioterapia" and q.number == 34 and q.question_type == "objective"
    )
    assert physio_q34.context and "Uma paciente com 29 anos" in physio_q34.context
    assert "\n34\n" not in physio_q34.context
    assert "Considerando o caso clínico" in physio_q34.statement
    assert "I." in physio_q34.statement and "IV." in physio_q34.statement
    assert physio_q34.alternatives["E"] == "II, III e IV."

    assert len({q.id for q in questions}) == len(questions)
