"""Teste real da API de estatísticas usando Elasticsearch e índice descartável.

Executar com Elasticsearch ativo:
  docker compose run --rm api python -m scripts.smoke_stats_aggregations

O índice do acervo oficial não é modificado. Dados exclusivamente sintéticos.
"""
import json
import uuid
from collections import Counter, defaultdict
from unittest.mock import patch

from elasticsearch import Elasticsearch
from fastapi.testclient import TestClient

from app import config
from app.main import app
from scripts.create_index import MAPPING


# Seis questões fictícias: há competências múltiplas e uma sem competência.
ROWS = (
    ("Enfermagem", 2023, ("Ética", "Segurança do paciente")),
    ("Enfermagem", 2023, ("Ética",)),
    ("Enfermagem", 2024, ("Segurança do paciente",)),
    ("Fisioterapia", 2023, ("Ética",)),
    ("Fisioterapia", 2024, ("Sustentabilidade",)),
    ("Fisioterapia", 2024, ()),
)


def build_document(idx: int, course: str, year: int, competencies: tuple[str, ...]):
    return {
        "id": f"teste-analitico-{idx}",
        "year": year,
        "area": "Saúde",
        "course": course,
        "section": "FG",
        "number": idx,
        "question_type": "objective",
        "statement": f"Questão fictícia para estatística {idx}.",
        "context": None,
        "alternatives": {"A": "Alternativa sintética"},
        "answer": None,
        "annulled": False,
        "competencies": list(competencies),
        "knowledge_objects": [],
        "source_pdf": "https://example.org/prova-sintetica.pdf",
        "source_pages": [1],
    }


def validate(es: Elasticsearch) -> dict:
    temp_index = "enade-stats-smoke-" + uuid.uuid4().hex[:12]
    created = False
    try:
        es.indices.create(index=temp_index, body=MAPPING)
        created = True
        for idx, (course, year, competencies) in enumerate(ROWS, start=1):
            es.index(index=temp_index, id=f"teste-analitico-{idx}",
                     document=build_document(idx, course, year, competencies))
        es.indices.refresh(index=temp_index)

        # TestClient executa as rotas FastAPI reais, mas redirecionadas apenas
        # neste processo ao índice descartável, sem atingir o corpus oficial.
        with patch.object(config, "ELASTICSEARCH_INDEX", temp_index):
            with TestClient(app) as client:
                courses_response = client.get("/api/stats/courses")
                comps_response = client.get("/api/stats/competencies")
        assert courses_response.status_code == 200, courses_response.text
        assert comps_response.status_code == 200, comps_response.text

        course_items = courses_response.json()["items"]
        comp_items = comps_response.json()["items"]
        courses = {row["course"]: row["count"] for row in course_items}
        assert len(courses) == len(course_items), "Cursos repetidos nas agregações"

        expected_courses = dict(Counter(course for course, _year, _comp in ROWS))
        assert courses == expected_courses, (courses, expected_courses)
        assert sum(courses.values()) == es.count(index=temp_index)["count"] == len(ROWS)

        # Compara as contagens API, contagens da fixture e buscas term reais.
        for course, amount in courses.items():
            assert es.count(index=temp_index, query={
                "term": {"course": course}
            })["count"] == amount

        expected = defaultdict(lambda: defaultdict(int))
        for _course, year, competencies in ROWS:
            for competency in competencies:
                expected[competency][year] += 1

        actual = {}
        for bucket in comp_items:
            years = {int(y["key"]): y["doc_count"] for y in bucket["years"]["buckets"]
                     if y["doc_count"] > 0}
            assert bucket["doc_count"] == sum(years.values())
            actual[bucket["key"]] = years

            for year, amount in years.items():
                result = es.count(index=temp_index, query={"bool": {"filter": [
                    {"term": {"competencies": bucket["key"]}},
                    {"term": {"year": year}},
                ]}})
                assert result["count"] == amount, (bucket["key"], year, amount)

        expected_dict = {k: dict(v) for k, v in expected.items()}
        assert actual == expected_dict, (actual, expected_dict)
        assert len(actual) == len(comp_items), "Competências repetidas na agregação"

        return {
            "status": "passed",
            "scope": "dados_sinteticos_em_indice_descartavel",
            "documents_indexed": len(ROWS),
            "counts_by_course": courses,
            "counts_by_competency_and_year": actual,
            "matches_direct_elasticsearch_counts": True,
            "note": "Não representa cobertura nem qualidade do corpus oficial ENADE.",
        }
    finally:
        if created:
            es.indices.delete(index=temp_index)


def main():
    es = Elasticsearch(config.ELASTICSEARCH_URL, request_timeout=20)
    assert es.ping(), "Elasticsearch indisponível"
    print(json.dumps(validate(es), ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
