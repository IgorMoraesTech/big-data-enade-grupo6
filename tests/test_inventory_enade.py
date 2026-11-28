import csv
from pathlib import Path

import httpx
import pytest

from scripts.inventory_enade import (
    FIELDS,
    check_url,
    load_manifest,
    summarize,
    update_local_statuses,
)


def test_manifest_contains_two_real_courses_and_official_documents():
    root = Path(__file__).resolve().parents[1]
    rows = load_manifest(root / "data" / "manifest.csv")

    assert len(rows) == 8
    assert {row["curso"] for row in rows} == {
        "Fisioterapia",
        "Enfermagem",
    }
    assert {row["tipo_documento"] for row in rows} == {
        "prova",
        "gabarito",
        "padrao_resposta",
        "diretriz",
    }
    assert {row["formato"] for row in rows} == {"pdf"}
    assert all(row["url_oficial"].startswith("https://") for row in rows)
    assert all(row["nome_arquivo"].endswith(".pdf") for row in rows)

    riep = [
        row for row in rows
        if "riep.inep.gov.br" in row["url_oficial"]
    ]
    assert len(riep) == 8
    assert all("/bitstreams/" in row["url_oficial"] for row in riep)
    assert all(row["url_oficial"].endswith("/download") for row in riep)


def test_summary_distinguishes_link_download_and_processing(tmp_path):
    rows = [
        {
            "ano": "2023",
            "curso": "Enfermagem",
            "area": "Saúde",
            "tipo_documento": "prova",
            "formato": "pdf",
            "url_oficial": "https://download.inep.gov.br/prova.pdf",
            "nome_arquivo": "prova.pdf",
            "status_link": "disponivel",
            "status_local": "baixado",
        }
    ]

    raw = tmp_path / "data" / "raw"
    processed = tmp_path / "data" / "output"
    raw.mkdir(parents=True)
    processed.mkdir(parents=True)
    (raw / "prova.pdf").write_bytes(b"%PDF-1.4")

    result = summarize(rows, tmp_path)

    assert result["identificados"] == 1
    assert result["disponiveis"] == 1
    assert result["baixados"] == 1
    assert result["processados"] == 0

    (processed / "prova.jsonl").write_text("{}\n", encoding="utf-8")

    assert summarize(rows, tmp_path)["processados"] == 1


def test_missing_document_cannot_have_url_or_filename(tmp_path):
    path = tmp_path / "manifest.csv"

    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerow(
            {
                "ano": "2023",
                "curso": "Enfermagem",
                "area": "Saúde",
                "tipo_documento": "prova",
                "formato": "pdf",
                "url_oficial": "https://example.gov.br/prova.pdf",
                "nome_arquivo": "",
                "status_link": "ausente",
                "status_local": "ausente",
            }
        )

    with pytest.raises(ValueError, match="não pode ter URL/nome"):
        load_manifest(path)


def test_duplicate_course_year_and_document_type_is_rejected(tmp_path):
    root = Path(__file__).resolve().parents[1]
    rows = load_manifest(root / "data" / "manifest.csv")
    path = tmp_path / "manifest.csv"

    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows([rows[0], rows[0]])

    with pytest.raises(ValueError, match="duplicado"):
        load_manifest(path)


def test_local_status_is_independent_from_link_status(tmp_path):
    rows = [
        {
            "ano": "2023",
            "curso": "Enfermagem",
            "area": "Saúde",
            "tipo_documento": "prova",
            "formato": "pdf",
            "url_oficial": "https://example.gov.br/prova.pdf",
            "nome_arquivo": "prova.pdf",
            "status_link": "quebrado",
            "status_local": "nao_baixado",
        }
    ]

    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "prova.pdf").write_bytes(b"%PDF-1.4")

    update_local_statuses(rows, raw)

    assert rows[0]["status_link"] == "quebrado"
    assert rows[0]["status_local"] == "baixado"


def test_manifest_rejects_filename_extension_mismatch(tmp_path):
    root = Path(__file__).resolve().parents[1]
    rows = load_manifest(root / "data" / "manifest.csv")
    rows[0]["nome_arquivo"] = "prova.html"
    path = tmp_path / "manifest.csv"

    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    with pytest.raises(ValueError, match="Extensão incompatível"):
        load_manifest(path)


def test_manifest_accepts_html_guideline(tmp_path):
    root = Path(__file__).resolve().parents[1]
    row = load_manifest(root / "data" / "manifest.csv")[0].copy()
    row.update(
        tipo_documento="diretriz",
        formato="html",
        url_oficial="https://www.gov.br/inep/portaria.html",
        nome_arquivo="portaria.html",
    )
    path = tmp_path / "manifest.csv"

    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerow(row)

    assert load_manifest(path)[0]["formato"] == "html"


def test_check_url_falls_back_to_get_when_head_is_not_supported():
    def handler(request):
        if request.method == "HEAD":
            return httpx.Response(405, request=request)

        assert request.headers["Range"] == "bytes=0-0"
        return httpx.Response(206, request=request)

    transport = httpx.MockTransport(handler)

    with httpx.Client(transport=transport) as client:
        result = check_url(client, "https://example.gov.br/prova.pdf")

    assert result == "disponivel"


def test_check_url_marks_not_found_as_broken():
    def handler(request):
        return httpx.Response(404, request=request)

    transport = httpx.MockTransport(handler)

    with httpx.Client(transport=transport) as client:
        result = check_url(client, "https://example.gov.br/prova.pdf")

    assert result == "quebrado"


def test_check_url_returns_not_verified_for_server_error():
    def handler(request):
        return httpx.Response(503, request=request)

    transport = httpx.MockTransport(handler)

    with httpx.Client(transport=transport) as client:
        result = check_url(client, "https://example.gov.br/prova.pdf")

    assert result == "nao_verificado"