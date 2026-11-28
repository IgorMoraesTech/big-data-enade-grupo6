"""Regressões para múltiplos cadernos no mesmo curso/ano, sem PDFs 2025."""
import csv

import httpx
import pytest

from scripts.inventory_enade import FIELDS, load_manifest
from scripts.download_enade import CATALOG_FIELDS, process_manifest, read_catalog


def manifest_rows():
    result = []
    for n in range(1, 6):
        for kind in ("prova", "gabarito"):
            result.append({
                "ano": "2025", "curso": "Curso de teste", "area": "Saúde",
                "tipo_documento": kind, "formato": "pdf",
                "url_oficial": f"https://inep.gov.br/2025/{kind}/caderno-{n}.pdf",
                "nome_arquivo": f"2025_{kind}_caderno-{n}.pdf",
                "status_link": "disponivel", "status_local": "nao_baixado",
                "modalidade": "bacharelado", "caderno": f"caderno-{n}",
            })
    return result


def write_rows(path, rows):
    with path.open("w", encoding="utf-8", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def test_five_2025_booklets_and_answer_keys_are_distinct(tmp_path):
    path = tmp_path / "manifest.csv"
    write_rows(path, manifest_rows())
    rows = load_manifest(path)
    assert len(rows) == 10
    provas = {x["caderno"] for x in rows if x["tipo_documento"] == "prova"}
    gabaritos = {x["caderno"] for x in rows if x["tipo_documento"] == "gabarito"}
    assert provas == gabaritos == {f"caderno-{i}" for i in range(1, 6)}


def test_true_duplicates_are_still_rejected(tmp_path):
    rows = manifest_rows()
    rows.append(dict(rows[0], url_oficial="https://inep.gov.br/other.pdf",
                     nome_arquivo="other.pdf"))
    path = tmp_path / "manifest.csv"
    write_rows(path, rows)
    with pytest.raises(ValueError, match="duplicado"):
        load_manifest(path)


def test_variants_cannot_overwrite_same_file_or_share_source_url(tmp_path):
    rows = manifest_rows()
    rows[2]["nome_arquivo"] = rows[0]["nome_arquivo"]
    path = tmp_path / "manifest.csv"
    write_rows(path, rows)
    with pytest.raises(ValueError, match="Nome de arquivo repetido"):
        load_manifest(path)
    rows[2]["nome_arquivo"] = "different.pdf"
    rows[2]["url_oficial"] = rows[0]["url_oficial"]
    write_rows(path, rows)
    with pytest.raises(ValueError, match="URL de documento repetida"):
        load_manifest(path)


def test_downloader_preserves_five_proofs_and_five_keys(tmp_path):
    path = tmp_path / "manifest.csv"
    write_rows(path, manifest_rows())
    calls = []

    def response(request):
        calls.append(str(request.url))
        return httpx.Response(200, content=b"%PDF-1.7\ncaderno ficticio", request=request)

    catalog = tmp_path / "catalog.csv"
    with httpx.Client(transport=httpx.MockTransport(response)) as client:
        first = process_manifest(
            path, tmp_path / "raw", catalog, client=client, sleep=lambda _: None
        )
        second = process_manifest(
            path, tmp_path / "raw", catalog, client=client, sleep=lambda _: None
        )
    assert first["baixados_nesta_execucao"] == 10
    assert first["catalogados"] == 10
    assert second["reutilizados_locais"] == 10
    assert second["catalogados"] == 10
    assert len(calls) == 10
    actual = read_catalog(catalog)
    assert len({(r["tipo_documento"], r["modalidade"], r["caderno"]) for r in actual}) == 10
    assert {r["caderno"] for r in actual} == {f"caderno-{i}" for i in range(1, 6)}


def test_legacy_catalog_is_read_with_empty_variant(tmp_path):
    path = tmp_path / "catalog.csv"
    columns = CATALOG_FIELDS[:-2]
    row = {field: "exemplo" for field in columns}
    row.update(ano="2023", curso="Enfermagem", tipo_documento="prova")
    with path.open("w", encoding="utf-8", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=columns)
        writer.writeheader()
        writer.writerow(row)
    read = read_catalog(path)
    assert len(read) == 1
    assert read[0]["modalidade"] == ""
    assert read[0]["caderno"] == ""
