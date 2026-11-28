"""Smoke real do analisador PT-BR do Elasticsearch; usa índice descartável.

Executar dentro do contêiner API, com Elasticsearch do laboratório ativo:
  docker compose run --rm api python -m scripts.smoke_elastic_analysis
Não altera o índice ENADE principal. As consultas usam dados sintéticos.
"""
import json
import uuid
from pathlib import Path

from elasticsearch import Elasticsearch

from app import config
from scripts.create_index import MAPPING


def tokens(es: Elasticsearch, index: str, text: str) -> set[str]:
    result = es.indices.analyze(index=index, body={
        "analyzer": "enade_pt",
        "text": text,
    })
    return {item["token"] for item in result["tokens"]}


def count_matches(es: Elasticsearch, index: str, query: str) -> int:
    result = es.search(index=index, body={
        "query": {"match": {"statement": query}},
        "size": 0,
        "track_total_hits": True,
    })
    return result["hits"]["total"]["value"]


def validate(es: Elasticsearch) -> dict:
    name = "enade-analysis-smoke-" + uuid.uuid4().hex[:12]
    created = False
    try:
        es.indices.create(index=name, body=MAPPING)
        created = True

        mapping = es.indices.get_mapping(index=name)[name]["mappings"]["properties"]
        assert mapping["statement"]["type"] == "text"
        assert mapping["statement"]["analyzer"] == "enade_pt"
        assert mapping["course"]["type"] == "keyword"
        assert mapping["year"]["type"] == "integer"

        # Compara o analisador REAL, incluindo normalização e acentos.
        accented = tokens(es, name, "ÉTICA")
        plain = tokens(es, name, "etica")
        assert accented and accented == plain, (accented, plain)

        singular = tokens(es, name, "profissional")
        plural = tokens(es, name, "profissionais")
        # O stemmer brasileiro nao promete igualar todas as formas flexionadas:
        # na versao testada, profissional -> profissional e profissionais -> profission.
        # Confirmar que houve stemming, sem exigir equivalencia nao garantida.
        assert singular and plural and plural != {"profissionais"}, (singular, plural)

        # 'ética, moral' é um sinônimo configurado no analisador.
        es.index(index=name, id="sintetico-01", document={
            "id": "sintetico-01",
            "year": 2023,
            "area": "Saúde",
            "course": "Curso de Teste",
            "section": "FG",
            "number": 1,
            "question_type": "objective",
            "statement": "A conduta moral profissional deve ser discutida.",
            "context": None,
            "alternatives": {"A": "Sim"},
            "answer": None,
            "annulled": False,
            "competencies": [],
            "knowledge_objects": [],
            "source_pdf": "https://example.org/sintetico.pdf",
            "source_pages": [1],
        }, refresh="wait_for")

        by_moral = count_matches(es, name, "moral")
        by_ethics = count_matches(es, name, "ética")
        assert by_moral == 1, by_moral
        assert by_ethics == 1, by_ethics

        settings = es.indices.get_settings(index=name)[name]["settings"]["index"]
        assert int(settings["number_of_shards"]) == 1
        assert int(settings["number_of_replicas"]) == 0

        return {
            "status": "passed",
            "scope": "indice_temporario_com_documento_sintetico",
            "analyzer": "enade_pt",
            "accent_normalization": True,
            "stemming_ptbr": True,
            "stemming_example_singular": sorted(singular),
            "stemming_example_plural": sorted(plural),
            "synonym_match_ethics_moral": True,
            "mapping_types_validated": ["statement:text", "course:keyword", "year:integer"],
            "shards": 1,
            "replicas": 0,
            "matches_query_moral": by_moral,
            "matches_query_etica": by_ethics,
            "note": "Nao mede corpus oficial ou desempenho em escala.",
        }
    finally:
        if created:
            es.indices.delete(index=name)


def main():
    es = Elasticsearch(config.ELASTICSEARCH_URL, request_timeout=20)
    assert es.ping(), "Elasticsearch nao esta disponivel"
    result = validate(es)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
