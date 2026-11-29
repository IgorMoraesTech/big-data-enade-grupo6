"""Testes locais (PDF fictício) de localização e segurança dos ativos visuais."""
import json

import fitz
import pytest

from app.schema import Question
from scripts.media_audit import scan, _markdown, load_questions


def make_pdf(path):
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text((40, 45), "QUESTAO 34 - ilustracao presente")
    image = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 50, 50), False)
    image.clear_with(0x3567AC)
    page.insert_image(fitz.Rect(75, 110, 195, 230), pixmap=image)
    page.insert_image(fitz.Rect(220, 120, 280, 180), pixmap=image)
    # Bloco matemático é apenas candidato textual.
    page.insert_text((75, 260), "x + y " + chr(0x2265) + " 0")
    # Tabela desenhada com traços e texto; find_tables heurístico.
    shape = page.new_shape()
    for x in (70, 180, 290):
        shape.draw_line(fitz.Point(x, 320), fitz.Point(x, 390))
    for y in (320, 355, 390):
        shape.draw_line(fitz.Point(70, y), fitz.Point(290, y))
    shape.finish(color=(0, 0, 0), width=1)
    shape.commit()
    for at, value in [((80, 343), "Curso"), ((193, 343), "Nota"),
                      ((80, 380), "A"), ((193, 380), "10")]:
        page.insert_text(at, value)
    doc.new_page().insert_text((40, 60), "QUESTAO 35 - somente texto")
    doc.save(path)
    doc.close()


def candidate(url, page):
    return Question(
        id="q-pag-00001" if page == 1 else "q-pag-00002",
        year=2023, course="Fisioterapia", area="Saude", section="CE",
        number=34 + page - 1, question_type="objective", statement="Texto",
        source_pdf=url, source_pages=[page],
    )


def test_media_candidates_keep_source_page_bbox_and_previews(tmp_path):
    pdf = tmp_path / "sample.pdf"
    make_pdf(pdf)
    url = "https://inep.gov.br/official.pdf"
    result = scan(pdf, url, [candidate(url, 1), candidate(url, 2)],
                  previews_dir=tmp_path / "previews")
    assert result["pages"] == 2
    assert result["verified_conversions"] == 0
    assert result["items"]
    images = [x for x in result["items"] if x["kind"] == "raster_image"]
    assert len(images) >= 1
    assert any(x["page"] == 1 for x in images)
    for item in result["items"]:
        assert item["source_pdf"] == url
        assert item["page"] in (1, 2)
        assert len(item["bbox_pt"]) == 4
        assert item["review_status"] == "pending_human_review"
        assert item["conversion_verified"] is False
        assert item["question_candidates"] == (
            ["q-pag-00001"] if item["page"] == 1 else ["q-pag-00002"])
        assert (tmp_path / "previews" / (item["id"] + ".png")).is_file()


def test_question_candidates_are_not_assigned_without_source_match(tmp_path):
    pdf = tmp_path / "sample.pdf"
    make_pdf(pdf)
    result = scan(pdf, "https://inep.gov.br/a.pdf",
                  [candidate("https://inep.gov.br/b.pdf", 1)])
    assert result["items"]
    assert all(x["question_candidates"] == [] for x in result["items"])


def test_limit_rejects_partial_silent_results(tmp_path):
    pdf = tmp_path / "sample.pdf"
    make_pdf(pdf)
    with pytest.raises(ValueError, match="Limite"):
        scan(pdf, max_items=1)


def test_question_candidates_need_url(tmp_path):
    pdf = tmp_path / "sample.pdf"
    make_pdf(pdf)
    with pytest.raises(ValueError, match="source_url"):
        scan(pdf, questions=[candidate("https://inep.gov.br/a.pdf", 1)])


def test_markdown_escapes_pipes_and_does_not_fabricate_cells():
    result = _markdown([["Cursos", "Total"], ["Med|Tec", "5"]])
    assert r"Med\|Tec" in result
    assert "| --- | --- |" in result
    assert _markdown([["A", "B"], ["x"]]) is None
    assert _markdown([["um"]]) is None


def test_corrupt_pdf_fails_without_export(tmp_path):
    pdf = tmp_path / "not_pdf.pdf"
    pdf.write_bytes(b"not a PDF")
    with pytest.raises(Exception):
        scan(pdf)


def test_load_questions_rejects_duplicate_ids(tmp_path):
    url = "https://inep.gov.br/official.pdf"
    q = candidate(url, 1)
    path = tmp_path / "questions.jsonl"
    path.write_text(q.model_dump_json() + "\n" + q.model_dump_json() + "\n",
                    encoding="utf-8")
    with pytest.raises(ValueError, match="duplicado"):
        load_questions(path)
