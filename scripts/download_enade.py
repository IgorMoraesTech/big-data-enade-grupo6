from __future__ import annotations

import argparse
import csv
import hashlib
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import httpx

from scripts.inventory_enade import MANIFEST, load_manifest

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
CATALOG = ROOT / "evidence" / "download_catalog.csv"
CATALOG_FIELDS = (
    "ano",
    "curso",
    "area",
    "tipo_documento",
    "formato",
    "url_origem",
    "nome_arquivo",
    "sha256",
    "tamanho_bytes",
    "metodo_obtencao",
    "data_registro_utc",
    "modalidade",
    "caderno",
)
USER_AGENT = "ENADE-Acervo-Downloader/1.0"
MAX_DOWNLOAD_BYTES = 40 * 1024 * 1024
RETRYABLE_STATUS = {408, 425, 429}


class DownloadError(RuntimeError):
    pass


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(256 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_content(path: Path, file_format: str) -> None:
    if not path.is_file() or path.stat().st_size == 0:
        raise DownloadError("Resposta vazia")

    with path.open("rb") as stream:
        header = stream.read(512)

    normalized = file_format.lower()
    if normalized == "pdf" and not header.startswith(b"%PDF-"):
        raise DownloadError("A resposta não possui assinatura PDF válida")
    if normalized == "html":
        sample = header.lstrip().lower()
        if not (
            sample.startswith(b"<!doctype html")
            or sample.startswith(b"<html")
            or b"<html" in sample
        ):
            raise DownloadError("A resposta não parece ser um documento HTML")
    if normalized not in {"pdf", "html"}:
        raise DownloadError(f"Formato não suportado: {file_format}")


def download_file(
    client: httpx.Client,
    url: str,
    target: Path,
    file_format: str,
    retries: int = 3,
    backoff: float = 0.5,
    max_bytes: int = MAX_DOWNLOAD_BYTES,
    sleep: Callable[[float], None] = time.sleep,
) -> dict[str, int | str]:
    if retries < 1:
        raise ValueError("retries deve ser maior ou igual a 1")

    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_name(target.name + ".part")
    last_error: Exception | None = None

    try:
        for attempt in range(retries):
            total = 0
            try:
                with client.stream("GET", url, follow_redirects=True) as response:
                    if response.status_code in RETRYABLE_STATUS or 500 <= response.status_code <= 599:
                        raise httpx.HTTPStatusError(
                            f"HTTP {response.status_code}",
                            request=response.request,
                            response=response,
                        )
                    if response.status_code >= 400:
                        raise DownloadError(f"HTTP {response.status_code} ao baixar {url}")
                    if not 200 <= response.status_code < 300:
                        raise DownloadError(
                            f"Status HTTP inesperado {response.status_code} ao baixar {url}"
                        )

                    with part.open("wb") as output:
                        for chunk in response.iter_bytes(256 * 1024):
                            if not chunk:
                                continue
                            total += len(chunk)
                            if total > max_bytes:
                                raise DownloadError(
                                    f"Arquivo excede o limite de {max_bytes} bytes"
                                )
                            output.write(chunk)

                validate_content(part, file_format)
                digest = sha256_file(part)
                size = part.stat().st_size
                os.replace(part, target)
                return {"sha256": digest, "tamanho_bytes": size}

            except DownloadError:
                raise
            except httpx.HTTPStatusError as exc:
                last_error = exc
                status = exc.response.status_code
                retryable = status in RETRYABLE_STATUS or 500 <= status <= 599
                if not retryable or attempt == retries - 1:
                    raise DownloadError(
                        f"Falha HTTP {status} ao baixar {url}"
                    ) from exc
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last_error = exc
                if attempt == retries - 1:
                    raise DownloadError(
                        f"Falha de conexão após {retries} tentativa(s): {url}"
                    ) from exc

            if attempt < retries - 1:
                sleep(backoff * (2 ** attempt))

        raise DownloadError(f"Falha ao baixar {url}") from last_error
    finally:
        if part.exists():
            part.unlink()


def read_catalog(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        columns = tuple(reader.fieldnames or ())
        legacy = CATALOG_FIELDS[:-2]
        if columns not in {CATALOG_FIELDS, legacy}:
            raise ValueError("Colunas inválidas no catálogo de downloads")
        rows = list(reader)
        if columns == legacy:
            for row in rows:
                row["modalidade"] = ""
                row["caderno"] = ""
        return rows


def write_catalog(rows: list[dict[str, str]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    try:
        with temporary.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=CATALOG_FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def catalog_key(row: dict[str, str]) -> tuple[str, str, str, str, str]:
    return (row["ano"], row["curso"], row["tipo_documento"],
            row["modalidade"].strip().casefold(), row["caderno"].strip().casefold())


def process_manifest(
    manifest_path: Path = MANIFEST,
    raw_dir: Path = RAW_DIR,
    catalog_path: Path = CATALOG,
    retries: int = 3,
    timeout: float = 30.0,
    force: bool = False,
    client: httpx.Client | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> dict[str, int]:
    manifest_rows = load_manifest(manifest_path)
    catalog_rows = read_catalog(catalog_path)
    catalog_by_key = {catalog_key(row): row for row in catalog_rows}
    downloaded = 0
    reused = 0
    failed = 0
    errors: list[str] = []

    owns_client = client is None
    http = client or httpx.Client(
        timeout=timeout,
        headers={"User-Agent": USER_AGENT},
        follow_redirects=True,
    )

    try:
        for row in manifest_rows:
            if row["status_link"] == "ausente" or not row["url_oficial"]:
                continue

            target = raw_dir / row["nome_arquivo"]
            key = catalog_key(row)

            local_valid = False
            if target.is_file() and not force:
                try:
                    validate_content(target, row["formato"])
                    metadata = {
                        "sha256": sha256_file(target),
                        "tamanho_bytes": str(target.stat().st_size),
                    }
                    reused += 1
                    local_valid = True
                    method = "reutilizado_local_sem_comprovacao_de_origem"
                except DownloadError:
                    local_valid = False

            if not local_valid:
                try:
                    metadata = download_file(
                        http,
                        row["url_oficial"],
                        target,
                        row["formato"],
                        retries=retries,
                        sleep=sleep,
                    )
                    downloaded += 1
                    method = "download_http"
                except (DownloadError, OSError) as exc:
                    failed += 1
                    errors.append(f"{row['nome_arquivo']}: {exc}")
                    continue

            catalog_by_key[key] = {
                "ano": row["ano"],
                "curso": row["curso"],
                "area": row["area"],
                "tipo_documento": row["tipo_documento"],
                "formato": row["formato"],
                "url_origem": row["url_oficial"],
                "nome_arquivo": row["nome_arquivo"],
                "sha256": str(metadata["sha256"]),
                "tamanho_bytes": str(metadata["tamanho_bytes"]),
                "metodo_obtencao": method,
                "data_registro_utc": datetime.now(timezone.utc).isoformat(),
                "modalidade": row["modalidade"].strip(),
                "caderno": row["caderno"].strip(),
            }
    finally:
        if owns_client:
            http.close()

    ordered_catalog = sorted(
        catalog_by_key.values(),
        key=lambda item: (item["ano"], item["curso"], item["tipo_documento"],
                          item["modalidade"], item["caderno"]),
    )
    write_catalog(ordered_catalog, catalog_path)

    result = {
        "identificados": len(manifest_rows),
        "baixados_nesta_execucao": downloaded,
        "reutilizados_locais": reused,
        "falhas": failed,
        "catalogados": len(ordered_catalog),
    }
    if errors:
        result["erros"] = errors
    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Baixa documentos oficiais do manifesto ENADE com validação e hash."
    )
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--raw-dir", type=Path, default=RAW_DIR)
    parser.add_argument("--catalog", type=Path, default=CATALOG)
    parser.add_argument("--retries", type=int, default=3)
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument(
        "--force",
        action="store_true",
        help="Baixa novamente mesmo quando o arquivo local já é válido.",
    )
    args = parser.parse_args()

    result = process_manifest(
        manifest_path=args.manifest,
        raw_dir=args.raw_dir,
        catalog_path=args.catalog,
        retries=args.retries,
        timeout=args.timeout,
        force=args.force,
    )
    for key, value in result.items():
        if key == "erros":
            for error in value:
                print(f"erro: {error}")
        else:
            print(f"{key}: {value}")
    if result["falhas"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
