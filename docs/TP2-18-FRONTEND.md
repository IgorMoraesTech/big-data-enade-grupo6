# TP2-18 — complementos da interface web

## objetivo e escopo

atender à apresentação de conteúdo estruturado em RF20 sem redesenhar a interface aprovada no PR #38. a busca pública, os filtros combinados (RF12), a paginação e o destaque (RF16), o login ldap, o carrinho e as exportações foram preservados.

## implementação

- `frontend/index.html`: a questão mostra **context** (texto-base) quando presente e o **statement** integral. o destaque recebido do Elasticsearch fica em um trecho separado, para evitar que a interface substitua o texto integral pelo fragmento truncado.
- `frontend/rich_content.js`: renderização **local**, sem cdn nem scripts de terceiros. não interpreta html arbitrário presente nos campos; escapa texto e atributos antes de montar os elementos. apresenta markdown básico (parágrafos, listas, cabeçalhos, ênfase, código e tabelas), um subconjunto de fórmulas latex (por exemplo `$x^2$`, `$\\frac{1}{2}$`, `$\\sqrt{x}$`) usando MathML nativo e fluxogramas mermaid simples `flowchart LR/TD` com setas `-->` e nós identificados.
- `app/main.py`: serve o módulo em `GET /assets/rich_content.js`.
- `scripts/smoke_browser.py`: teste com navegador Chromium e api simulada de questão estruturada, sem precisar publicar dados sintéticos no Elasticsearch.
- `.github/workflows/python.yml`: job dedicado ao teste de navegador.

## comandos de validação

```bash
python -m pytest -q
python -m playwright install --with-deps chromium
python scripts/smoke_browser.py
# a suíte docker continua executada pelo workflow End-to-end Docker smoke
```

o teste no navegador verifica texto-base, enunciado integral, fórmula renderizada, tabela, fluxograma, destaque, link da fonte/páginas, escaping de html, filtros/paginação e painel ldap recolhido/expandido. o smoke usa respostas simuladas da api: **não valida** conversão a partir do pdf oficial, precisão do extrator nem integração ldap real (coberta pelo docker e2e).

## limitações explícitas

- o interpretador de **latex não é completo**: comandos avançados ficam visíveis em formato literal ou parcialmente representados; renderiza somente expressões matemáticas comuns. o navegador deve suportar MathML.
- **mermaid não é completo**: são convertidos em svg fluxogramas lineares simples com direção LR/TD/TB e setas `-->`; diagramas complexos e outras sintaxes permanecem como bloco de código visível, sem execução.
- **markdown não é completo**: tabelas com pipes, listas, cabeçalhos, texto e código; não aceita html embutido nem imagens/links dinâmicos no conteúdo por segurança.
- quando o processo de extração não fornece formulação estruturada nem imagens, a interface não pode reconstruí-las. o tratamento real de mídias e a verificação com pdf oficial são responsabilidade da issue #8; a amostra manual de 50 questões continua na #23.
- a fonte só vira link quando `source_pdf` usa https; links de exemplos e campos de origem não validados não provam rastreabilidade oficial.

**estado:** suporte de apresentação limitado, com critérios de cobertura documentados. não declarar suporte integral a latex/mermaid nem extração multimodal completa.
