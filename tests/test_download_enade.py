import csv
import hashlib
from pathlib import Path

import httpx
import pytest

from scripts.download_enade import (
    CATALOG_FIELDS,
    DownloadError,
    download_file,
    process_manifest,
)


def write_manifest(path: Path, url="https://official.example/prova.pdf"):
    fields = (
        "ano",
        "curso",
        "area",
        "tipo_documento",
        "formato",
        "url_oficial",
        "nome_arquivo",
        "status_link",
        "status_local",
    )
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerow({
            "ano": "2023",
            "curso": "Enfermagem",
            "area": "Saúde",
            "tipo_documento": "prova",
            "formato": "pdf",
            "url_oficial": url,
            "nome_arquivo": "prova.pdf",
            "status_link": "disponivel",
            "status_local": "nao_baixado",
        })


def make_client(handler):
    return httpx.Client(
        transport=httpx.MockTransport(handler),
        headers={"User-Agent": "test"},
    )


def test_download_writes_pdf_and_sha256_catalog_then_reuses_local_file(tmp_path):
    manifest = tmp_path / "manifest.csv"
    raw = tmp_path / "raw"
    catalog = tmp_path / "downloads" / "catalog.csv"
    write_manifest(manifest)
    pdf = b"%PDF-1.7\nconteudo de teste"
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(200, content=pdf, request=request)

    with make_client(handler) as client:
        first = process_manifest(manifest, raw, catalog, client=client)
        second = process_manifest(manifest, raw, catalog, client=client)

    assert first["baixados_nesta_execucao"] == 1
    assert first["reutilizados_locais"] == 0
    assert second["baixados_nesta_execucao"] == 0
    assert second["reutilizados_locais"] == 1
    assert len(requests) == 1
    assert (raw / "prova.pdf").read_bytes() == pdf

    with catalog.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert tuple(rows[0]) == CATALOG_FIELDS
    assert rows[0]["url_origem"] == "https://official.example/prova.pdf"
    assert rows[0]["sha256"] == hashlib.sha256(pdf).hexdigest()
    assert rows[0]["tamanho_bytes"] == str(len(pdf))
    assert rows[0]["metodo_obtencao"] == "reutilizado_local_sem_comprovacao_de_origem"


def test_retries_server_error_with_exponential_backoff(tmp_path):
    target = tmp_path / "prova.pdf"
    calls = []
    sleeps = []
    pdf = b"%PDF-1.7\nok"

    def handler(request):
        calls.append(request)
        if len(calls) < 3:
            return httpx.Response(503, request=request)
        return httpx.Response(200, content=pdf, request=request)

    with make_client(handler) as client:
        result = download_file(
            client,
            "https://official.example/prova.pdf",
            target,
            "pdf",
            retries=3,
            backoff=0.25,
            sleep=sleeps.append,
        )

    assert len(calls) == 3
    assert sleeps == [0.25, 0.5]
    assert result["tamanho_bytes"] == len(pdf)
    assert target.read_bytes() == pdf


def test_does_not_retry_client_error(tmp_path):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(404, request=request)

    with make_client(handler) as client:
        with pytest.raises(DownloadError, match="HTTP 404"):
            download_file(
                client,
                "https://official.example/missing.pdf",
                tmp_path / "missing.pdf",
                "pdf",
                retries=4,
                sleep=lambda _: None,
            )

    assert len(calls) == 1
    assert not (tmp_path / "missing.pdf").exists()


def test_invalid_pdf_does_not_replace_existing_file(tmp_path):
    target = tmp_path / "prova.pdf"
    target.write_bytes(b"%PDF-1.7\narquivo anterior")

    def handler(request):
        return httpx.Response(200, content=b"<html>erro</html>", request=request)

    with make_client(handler) as client:
        with pytest.raises(DownloadError, match="assinatura PDF"):
            download_file(
                client,
                "https://official.example/prova.pdf",
                target,
                "pdf",
                sleep=lambda _: None,
            )

    assert target.read_bytes() == b"%PDF-1.7\narquivo anterior"
    assert not target.with_name("prova.pdf.part").exists()


def test_download_rejects_response_over_size_limit(tmp_path):
    def handler(request):
        return httpx.Response(200, content=b"%PDF-" + b"x" * 20, request=request)

    with make_client(handler) as client:
        with pytest.raises(DownloadError, match="excede o limite"):
            download_file(
                client,
                "https://official.example/prova.pdf",
                tmp_path / "large.pdf",
                "pdf",
                max_bytes=10,
                sleep=lambda _: None,
            )

    assert not (tmp_path / "large.pdf").exists()


def test_manifest_failure_is_reported_and_catalog_is_created(tmp_path):
    manifest = tmp_path / "manifest.csv"
    write_manifest(manifest)
    raw = tmp_path / "raw"
    catalog = tmp_path / "catalog.csv"

    def handler(request):
        return httpx.Response(404, request=request)

    with make_client(handler) as client:
        result = process_manifest(
            manifest,
            raw,
            catalog,
            client=client,
            retries=3,
            sleep=lambda _: None,
        )

    assert result["falhas"] == 1
    assert result["catalogados"] == 0
    assert result["erros"]
    with catalog.open(encoding="utf-8", newline="") as stream:
        assert list(csv.DictReader(stream)) == []
