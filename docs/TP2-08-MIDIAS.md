# TP2-08 — inventário auditável de mídias por página

## Escopo implementado

O extrator de questões da #6 continua inalterado e o esquema `Question` permanece compatível. O novo `scripts/media_audit.py` analisa **o PDF local original**, registra candidatos visuais e permite exportar recortes PNG para conferência. A implementação não usa LLM, OCR nem rede, portanto não gera custo de modelo e **não inventa** LaTeX, Markdown ou Mermaid a partir de uma imagem.

Categorias:
- `raster_image`: imagem raster inserida no PDF, com página física, coordenadas (pontos PDF), dimensões e recorte;
- `table_candidate`: tabela detectada heuristicamente por PyMuPDF, texto das células em `markdown_candidate` sujeito a revisão;
- `math_text_candidate`: bloco textual com símbolos matemáticos reconhecíveis, mas sem conversão para LaTeX.

Cada candidato tem `review_status=pending_human_review` e `conversion_verified=false`. Ao fornecer um JSONL de questões, o programa lista `question_candidates` por coincidência da **URL exata do PDF e da página**, sem associar a figura automaticamente a uma questão (uma página pode conter várias). O resultado inclui `source_pdf`, `source_file`, `page` e `bbox_pt` para rastreabilidade. O limite de 1000 itens causa erro explícito, em vez de truncar resultados.

## Comandos

```bash
python -m scripts.media_audit \
  --pdf data/raw/2023_PV_fisioterapia.pdf \
  --source-url 'https://riep.inep.gov.br/bitstreams/b1b9d85b-a2b4-4d2d-bc8b-22db3713767b/download' \
  --jsonl data/output/questoes.jsonl \
  --output data/output/midias_fisioterapia.json \
  --previews-dir data/output/previews
python -m pytest -q tests/test_media_audit.py
```

Os recortes e metadados devem ficar em `data/output/`, ignorado pelo Git, e só ser disponibilizados após checagem dos direitos de reprodução e da qualidade. Não publicar um suposto resultado de conversão sem revisão do PDF e sua página.

## Testes e limitações

Testes `tests/test_media_audit.py` geram **PDF sintético** (imagem raster, tabela com linhas e bloco matemático) para confirmar localização, página/retângulo, recorte PNG, não associação indevida a fonte diferente, limite de itens, PDF inválido, escaping de tabela e IDs duplicados.

**A etapa ainda não satisfaz integralmente RF04 / issue #8:** uma imagem ou diagrama não é convertido automaticamente para Mermaid; fórmulas gráficas não viram LaTeX; tabelas vetoriais podem ser detectadas incompletas; blocos podem apresentar ordem ou textos incorretos. Vetores, diagramas e figuras compostos apenas por desenhos não são capturados como `raster_image`. Sem acesso e revisão de exemplos de páginas oficiais relevantes, não declarar a conversão como validada. O frontend da #18 só apresenta sintaxes estruturadas **quando elas já estão presentes no conteúdo**.

Próximo critério para fechar: executar o detector sobre PDFs oficiais 2023/2025, revisar visualmente candidatos com página e questão, confirmar ou corrigir tabelas/fórmulas/diagramas representativos e registrar erros. A avaliação das 50 questões segue com o Álvaro (#23), sem interferência desta ferramenta.
