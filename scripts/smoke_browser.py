"""Teste real em Chromium, com API simulada (não substitui Docker E2E).
Uso: python scripts/smoke_browser.py (requer playwright e Chromium).
"""
import functools
import json
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0),
        functools.partial(QuietHandler, directory=str(ROOT)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    queries = []

    def mock_api(route):
        path = urlsplit(route.request.url)
        if path.path == "/api/questions":
            params = parse_qs(path.query)
            queries.append(params)
            number = int(params.get("page", ["1"])[0])
            statement = (
                "texto integral da questão com muitos detalhes. "
                "fórmula: $\\frac{1}{2}$.\n\n"
                "| categoria | valor |\n| --- | --- |\n| a | 10 |\n\n"
                + chr(96)*3 + "mermaid\nflowchart LR\nA[Entrada] --> B[Saída]\n" + chr(96)*3
            )
            item = {
                "id": "q-example" if number == 1 else "q-second",
                "year": 2023, "course": "Fisioterapia", "area": "Saúde",
                "section": "CE", "question_type": "objective", "number": 34,
                "context": "caso completo: <img src=x onerror=alert(1)>",
                "statement": statement,
                "alternatives": {"A": "primeira opção"},
                "source_pdf": "https://riep.inep.gov.br/example.pdf",
                "source_pages": [10, 11],
                "highlights": {"statement": ["<mark>texto</mark> encontrado"]},
            }
            route.fulfill(status=200, content_type="application/json",
                body=json.dumps({"total": 11, "page": number,
                                 "page_size": 10, "items": [item], "cache_hit": False}))
        elif path.path == "/api/cart":
            route.fulfill(status=200, content_type="application/json",
                          body='{"count":0,"items":[]}')
        elif path.path == "/api/auth/me":
            route.fulfill(status=401, content_type="application/json",
                          body='{"detail":"not authenticated"}')
        else:
            route.fulfill(status=404, body="not mocked")

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.route("**/assets/rich_content.js",
                lambda route: route.fulfill(
                    path=str(ROOT / "frontend" / "rich_content.js"),
                    content_type="application/javascript"))
            page.route("**/api/**", mock_api)
            url = "http://127.0.0.1:" + str(server.server_port) + "/frontend/index.html"
            page.goto(url, wait_until="networkidle")
            page.get_by_text("texto integral da questão", exact=False).first.wait_for()
            assert page.locator("#authPanel").is_hidden()
            assert page.locator("#results .question-context").count() == 1
            assert page.locator("#results math mfrac").count() == 1, "LaTeX não renderizado"
            assert page.locator("#results .rich-table table").count() == 1, "Markdown não renderizado"
            assert page.locator("#results .mermaid-source svg").count() == 1, "Mermaid não renderizado"
            assert page.locator("#results mark").count() == 1, "highlight ausente"
            assert page.locator("#results img").count() == 0, "HTML inseguro interpretado"
            assert page.locator("#results a[target=_blank]").count() == 1
            assert "10, 11" in page.locator("#results").inner_text()
            page.get_by_role("button", name="Próxima").click()
            page.get_by_text("Página 2 de 2").wait_for()
            assert any(x.get("page") == ["2"] for x in queries)
            page.locator("#year").fill("2023")
            page.locator("#query").fill("ética")
            page.get_by_role("button", name="Buscar").click()
            page.get_by_text("Página 1 de 2").wait_for()
            assert any(x.get("year") == ["2023"] and x.get("q") == ["ética"]
                       and x.get("page") == ["1"] for x in queries)
            page.get_by_role("button", name="Entrar").click()
            assert page.locator("#authPanel").is_visible()
            page.get_by_role("button", name="Fechar painel de conta").click()
            assert page.locator("#authPanel").is_hidden()
            assert not errors, "erros no navegador: " + repr(errors)
            browser.close()
        print("Chromium: busca, filtro, paginação, destaque, contexto, "
              "Markdown/LaTeX/Mermaid, escaping, painel LDAP: OK")
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
