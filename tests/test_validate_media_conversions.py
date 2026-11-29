"""O portão RF04 é testado com PDFs SINTÉTICOS, não provas do INEP."""
import hashlib

import fitz
import pytest

from scripts.validate_media_conversions import validate, check_format


def example(tmp_path):
    pdfs, sources, items = {}, [], []
    for course in ("Enfermagem", "Fisioterapia"):
        pdf = tmp_path / f"{course.lower()}.pdf"
        with fitz.open() as doc:
            pg = doc.new_page(width=595, height=842)
            pg.insert_text((50, 70), "Tabela ilustrativa e formula")
            doc.save(pdf)
        pdfs[course] = pdf
        url = "https://example.org/" + course.lower() + ".pdf"
        sources.append({"course": course, "source_pdf": url,
                        "pdf_pages": 1,
                        "pdf_sha256": hashlib.sha256(pdf.read_bytes()).hexdigest()})
        items.append({"course": course, "id": "midia-" + course.lower(),
                      "kind": "table_candidate", "page": 1,
                      "source_pdf": url, "bbox_pt": [40, 90, 280, 150],
                      "review_status": "pending_human_review",
                      "conversion_verified": False})
    proposal = {"course": "Enfermagem", "media_id": "midia-enfermagem",
                "format": "markdown", "content": "| Nome | Nota |\n| --- | --- |\n| A | 10 |"}
    return {"sources": sources, "items": items}, pdfs, proposal


def test_validation_is_structural_and_not_human_review(tmp_path):
    audit, pdfs, proposal = example(tmp_path)
    result = validate(audit, [proposal], pdfs)
    assert result["status"] == "structural_validation_only"
    assert result["number_of_verified_conversions"] == 0
    assert result["items"][0]["review_status"] == "pending_visual_fidelity_review"
    assert result["items"][0]["conversion_verified"] is False
    assert result["items"][0]["page"] == 1
    assert result["items"][0]["pdf_sha256"] == audit["sources"][0]["pdf_sha256"]


@pytest.mark.parametrize("replacement,pattern", [
    ({"media_id": "desconhecida"}, "inventário"),
    ({"format": "latex", "content": "x^2"}, "Formato"),
    ({"content": "| A | B |\n| --- | --- |\n| 1 |"}, "colunas"),
    ({"content": "| A | B |\n| -- | --- |\n| 1 | 2 |"}, "Separador"),
])
def test_fails_closed_on_wrong_candidate_or_conversion(tmp_path, replacement, pattern):
    audit, pdfs, proposal = example(tmp_path)
    proposal.update(replacement)
    with pytest.raises(ValueError, match=pattern):
        validate(audit, [proposal], pdfs)


def test_rejects_tampered_or_wrong_source(tmp_path):
    audit, pdfs, proposal = example(tmp_path)
    pdfs["Enfermagem"].write_bytes(pdfs["Enfermagem"].read_bytes() + b"altered")
    with pytest.raises(ValueError, match="SHA-256"):
        validate(audit, [proposal], pdfs)


def test_rejects_duplicate_media_and_outside_pdf(tmp_path):
    audit, pdfs, proposal = example(tmp_path)
    with pytest.raises(ValueError, match="duplicada"):
        validate(audit, [proposal, proposal], pdfs)
    audit["items"][0]["bbox_pt"] = [10, 800, 300, 900]
    with pytest.raises(ValueError, match="fora da página"):
        validate(audit, [proposal], pdfs)


def test_rejects_ambiguous_inventory(tmp_path):
    audit, pdfs, proposal = example(tmp_path)
    audit["items"].append(dict(audit["items"][0]))
    with pytest.raises(ValueError, match="duplicados"):
        validate(audit, [proposal], pdfs)


def test_markdown_escape_formula_and_raster_policy():
    check_format("table_candidate", "markdown",
                 "| Curso | Valor |\n| --- | --- |\n| Med\\|Tec | 5 |")
    check_format("math_text_candidate", "latex", r"\frac{1}{2}")
    with pytest.raises(ValueError, match="proibido"):
        check_format("math_text_candidate", "latex", r"\input{arquivo}")
    check_format("raster_image", "preserve_original", "preserve_original")
    with pytest.raises(ValueError, match="Preservação"):
        check_format("raster_image", "preserve_original", "foto inventada")


def test_mermaid_manual_proposal_is_not_semantic_validation(tmp_path):
    audit, pdfs, proposal = example(tmp_path)
    audit["items"][0]["kind"] = "raster_image"
    proposal["format"] = "mermaid"
    proposal["content"] = "flowchart LR\nA[Entrada] --> B[Saída]"
    result = validate(audit, [proposal], pdfs)
    assert result["items"][0]["conversion_verified"] is False
    with pytest.raises(ValueError, match="Mermaid"):
        check_format("raster_image", "mermaid", "sequenceDiagram\nA->>B: oi")
    with pytest.raises(ValueError, match="Fluxograma"):
        check_format("raster_image", "mermaid",
                     "flowchart LR\nA[Entrada] --> B[Saída]\nclick B alert(1)")
