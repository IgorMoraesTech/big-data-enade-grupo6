"""Testes unitários do carrinho sem infraestrutura externa."""
import json

import fitz
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from app import cart, auth


class RedisFake:
    def __init__(self):
        self.data = {}

    def get(self, key):
        return self.data.get(key)

    def setex(self, key, ttl, value):
        assert ttl == cart.TTL
        self.data[key] = value


def make_client(monkeypatch):
    db = RedisFake()
    monkeypatch.setattr(cart, "get_redis", lambda: db)
    monkeypatch.setattr(auth, "get_redis", lambda: db)

    def question(qid, include_answer=False):
        if qid != "q1":
            raise HTTPException(404, "Não encontrada")
        result = {"id": "q1", "statement": "Ética", "course": "SI", "year": 2023,
                  "number": 1, "alternatives": {"A": "Sim"}, "source_pages": [1],
                  "source_pdf": "https://example.org/enade.pdf"}
        if include_answer:
            result["answer"] = "A"  # Apenas documento fictício do teste.
        return result

    monkeypatch.setattr(cart, "get_question", question)
    app = FastAPI()
    app.include_router(cart.router)
    app.state.redis = db
    return TestClient(app)


def test_add_remove_export_and_pdf(monkeypatch):
    client = make_client(monkeypatch)
    assert client.get("/api/cart").json()["count"] == 0
    response = client.post("/api/questions/q1/cart")
    assert response.status_code == 201
    assert response.json()["count"] == 1
    assert client.post("/api/questions/q1/cart").json()["count"] == 1
    json_response = client.get("/api/cart/export.json")
    assert json_response.status_code == 200
    assert json_response.headers["content-disposition"] == 'attachment; filename="questoes-enade.json"'
    assert json_response.headers["cache-control"] == "no-store"
    questions = json_response.json()["questions"]
    assert len(questions) == 1
    assert "answer" not in questions[0]
    pdf = client.get("/api/cart/export.pdf")
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF-")
    assert client.delete("/api/questions/q1/cart").json()["count"] == 0


def test_not_found(monkeypatch):
    client = make_client(monkeypatch)
    assert client.post("/api/questions/nope/cart").status_code == 404
    assert client.get("/api/cart").json()["count"] == 0


def test_cookie_is_random(monkeypatch):
    client = make_client(monkeypatch)
    client.cookies.set(cart.COOKIE, "invalid", domain="testserver.local", path="/")
    client.get("/api/cart")
    assert len(client.cookies[cart.COOKIE]) == 64


def test_empty_pdf():
    assert cart.render_pdf([]).startswith(b"%PDF-")


def test_exportacao_professor_exige_perfil_e_oculta_gabarito_publico(monkeypatch):
    client = make_client(monkeypatch)
    assert client.post("/api/questions/q1/cart").status_code == 201

    protected_json = "/api/professor/cart/export.json"
    protected_pdf = "/api/professor/cart/export.pdf"
    # Visitante: ambas restritas.
    assert client.get(protected_json).status_code == 401
    assert client.get(protected_pdf).status_code == 401

    # Sessão autenticada no Redis, mas com perfil estudante: ambas proibidas.
    token = "a" * 64
    client.app.state.redis.data[auth.session_key(token)] = json.dumps(
        {"username": "estudante", "role": "estudante"}
    )
    client.cookies.set(auth.SESSION_COOKIE, token)
    assert client.get(protected_json).status_code == 403
    assert client.get(protected_pdf).status_code == 403

    # Professor autorizado: exportação inclui campo restrito.
    client.app.state.redis.data[auth.session_key(token)] = json.dumps(
        {"username": "professor", "role": "professor"}
    )
    private_json = client.get(protected_json)
    assert private_json.status_code == 200
    assert private_json.headers["cache-control"] == "no-store"
    assert private_json.json()["questions"][0]["answer"] == "A"

    private_pdf = client.get(protected_pdf)
    assert private_pdf.status_code == 200
    assert private_pdf.content.startswith(b"%PDF-")
    assert private_pdf.headers["cache-control"] == "no-store"
    with fitz.open(stream=private_pdf.content, filetype="pdf") as doc:
        assert "Gabarito: A" in "".join(page.get_text() for page in doc)

    # Mesmo conectado como professor, os endpoints PUBLICOS nao revelam respostas.
    public_json = client.get("/api/cart/export.json")
    assert "answer" not in public_json.json()["questions"][0]
    public_pdf = client.get("/api/cart/export.pdf")
    with fitz.open(stream=public_pdf.content, filetype="pdf") as doc:
        assert "Gabarito:" not in "".join(page.get_text() for page in doc)
