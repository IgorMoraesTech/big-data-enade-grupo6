"""Auditoria de mídia sobre PDFs sintéticos; nunca confundir com fontes INEP."""
import fitz
import pytest

from app.schema import Question
from scripts import audit_official_media


def synthetic_sources(tmp_path, monkeypatch):
    rows = []
    questions = []
    for course in ("Enfermagem", "Fisioterapia"):
        pdf = tmp_path / (course.lower() + ".pdf")
        doc = fitz.open()
        pg = doc.new_page()
        image = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 64, 64), False)
        image.clear_with(0xAABBCC)
        pg.insert_image(fitz.Rect(80, 100, 200, 220), pixmap=image)
        doc.save(pdf)
        doc.close()
        url = "https://riep.inep.gov.br/test/" + course.lower()
        rows.append(({"ano": "2023", "curso": course}, pdf, url))
        questions.append(Question(id=f"q-{course.lower()}-001", year=2023,
            course=course, area="Saude", section="FG", number=1,
            question_type="objective", statement="Questão fictícia",
            source_pdf=url, source_pages=[1]))
    monkeypatch.setattr(audit_official_media, "extract_manifest",
                        lambda *_args, **_kwargs: (questions, rows))
    return rows


def test_official_media_audit_keeps_source_pages_without_claiming_conversions(tmp_path, monkeypatch):
    rows = synthetic_sources(tmp_path, monkeypatch)
    result = audit_official_media.audit_media(
        tmp_path / "manifest.csv", tmp_path, previews_dir=tmp_path / "previews")
    assert result["status"] == "media_candidates_pending_human_review"
    assert result["number_of_verified_conversions"] == 0
    assert result["human_revisions_recorded"] == 0
    assert len(result["sources"]) == 2
    assert result["total_candidates"] >= 2
    for row, pdf, url in rows:
        summary = next(x for x in result["sources"] if x["course"] == row["curso"])
        assert summary["pdf_sha256"] and len(summary["pdf_sha256"]) == 64
        assert summary["pdf_pages"] == 1
        items = [i for i in result["items"] if i["course"] == row["curso"]]
        assert any(i["kind"] == "raster_image" for i in items)
        assert all(i["page"] == 1 and i["source_pdf"] == url for i in items)
        assert all(not i["conversion_verified"] for i in items)
        assert all(i["review_status"] == "pending_human_review" for i in items)
        assert all(i["question_candidates"] == [f"q-{row['curso'].lower()}-001"] for i in items)


def test_rejects_missing_proof(tmp_path, monkeypatch):
    rows = synthetic_sources(tmp_path, monkeypatch)
    monkeypatch.setattr(audit_official_media, "extract_manifest",
                        lambda *_args, **_kwargs: ([], rows[:1]))
    with pytest.raises(ValueError, match="duas provas"):
        audit_official_media.audit_media(tmp_path / "manifest.csv", tmp_path)


def test_rejects_non_2023_proof(tmp_path, monkeypatch):
    rows = synthetic_sources(tmp_path, monkeypatch)
    rows[0][0]["ano"] = "2025"
    with pytest.raises(ValueError, match="2023"):
        audit_official_media.audit_media(tmp_path / "manifest.csv", tmp_path)
