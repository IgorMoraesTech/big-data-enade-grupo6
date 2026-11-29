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

## Auditoria de fontes oficiais 2023 — etapa integrada

A ferramenta adicional `scripts/audit_official_media.py` usa o **mesmo extrator e manifesto** do pipeline (#6), identifica imagens raster, tabelas e pistas de fórmulas no PDF e registra, para cada candidato, curso, URL de origem, página física, retângulo em pontos, SHA-256 do arquivo e IDs das questões **que compartilham a página**. Quando houver várias questões na página, o vínculo continua apenas uma sugestão, não prova de correspondência semântica.

Com as duas provas em `data/raw`:

```bash
python -m scripts.audit_official_media --output data/output/media_oficial_2023.json --previews-dir data/output/previews_2023
python -m pytest -q tests/test_audit_official_media.py tests/test_media_audit.py
```

Também é possível executar **Actions → Auditoria de mídias ENADE oficiais (manual) → Run workflow**, que baixa as provas pelas URLs RIEP e publica o JSON de candidatos como artefato temporário (sem publicar PDFs ou recortes PNG). Limite de 3000 itens por PDF interrompe a execução se ultrapassado. A extração textual anterior, o gabarito e o JSONL do Álvaro não são modificados.

### Estratégia de tratamento, com responsabilidade explícita

- **Fórmulas**: quando texto matemático existe no PDF, preservar `raw_text` e página; só produzir LaTeX com conferência da expressão original. Se a fórmula estiver dentro de fotografia, a ferramenta registra imagem, mas não presume expressão.
- **Tabelas**: o `find_tables()` sugere região/células; `markdown_candidate` é rascunho, sujeito a revisão de cabeçalhos, linhas, vazios, células mescladas e unidades. Não publicar tabela sem inspeção.
- **Diagramas/fluxogramas**: guardar recorte e posição; converter manualmente em Mermaid somente se as relações, setas e rótulos puderem ser confirmados. **Fotografias, radiografias, gráficos e ilustrações não devem ser disfarçados de fluxograma Mermaid.**
- **Modelos LLM/OCR**: esta etapa não utiliza. Custo de modelo por execução: zero; não há estimativa de taxa de erro de conversões que não foram realizadas.

### Evidência e interpretação

Os PDFs de Enfermagem e Fisioterapia 2023 foram obtidos via RIEP no pipeline oficial [Actions #46219440817](https://github.com/IgorMoraesTech/big-data-enade-grupo6/actions/runs/46219440817) com hashes registrados em `docs/TP2-07-INTEGRACAO-OFICIAL.md`. **A auditoria específica de mídia tem execução e artefatos próprios**: suas contagens só podem ser citadas após a execução do workflow de mídia.

Caso de interesse: fotografias e imagens que acompanham questões não são recuperadas do JSONL textual, logo a simples presença do enunciado no Elasticsearch não equivale à questão visual completa. A auditoria procura justamente esses casos com referência à página para conferir no PDF.

**Não fechar a #8 automaticamente** após o inventário: os critérios exigem exemplos reais revisados e conversão/registro de falhas. O JSON resultante contém `number_of_verified_conversions=0` e `human_revisions_recorded=0` até que exemplos tenham sido realmente validados.

## Resultado da primeira auditoria com provas oficiais

**Execução real:** [GitHub Actions #46220148661](https://github.com/IgorMoraesTech/big-data-enade-grupo6/actions/runs/46220148661), conclusão `success`, artefato `media-official-2023-audit` (ID 15292469908; retenção até 06/12/2026). Foram processadas 40 páginas de cada uma das duas provas, após download das fontes RIEP do manifesto, com os mesmos SHA-256 da auditoria da #7.

| Tipo de candidato | Enfermagem | Fisioterapia | Total |
|---|---:|---:|---:|
| Imagens raster | 7 | 8 | 15 |
| Possíveis tabelas | 51 | 47 | 98 |
| **Total de candidatos** | **58** | **55** | **113** |

Em 111 dos 113 registros há pelo menos uma questão extraída **na mesma página**. Isso não é uma associação inequívoca entre item visual e questão. Os 98 candidatos a tabelas são resultado **heurístico** e não devem ser apresentados como 98 tabelas verdadeiras; cabeçalhos, divisórias gráficas e elementos da diagramação podem gerar falsos positivos. O workflow retornou `warnings=[]` para ambos os arquivos, mas nenhum candidato recebeu validação de conversão.

### Exemplo com inspeção visual real — Enfermagem 2023, página física 3

No PDF oficial [Enfermagem 2023](https://riep.inep.gov.br/bitstreams/c54c9655-3ffe-4b4d-a5cc-dc02785b7af5/download), a **QUESTÃO 01 da Formação Geral** apresenta três fotografias vinculadas ao tema da fome/insegurança alimentar: duas lado a lado e uma abaixo. A página foi inspecionada visualmente, e esse fato está registrado em `evidence/media_review_2023.csv`.

A questão menciona explicitamente “texto e imagens”, de modo que a extração textual sem as fotografias não representa integralmente a questão. Não há fluxo de processo a ser convertido corretamente em Mermaid; a solução responsável é **manter a imagem original e sua referência**, eventualmente com uma descrição acessível revisada por pessoa. O registro manual observa a presença das três fotografias, **não** valida um texto alternativo, um mapeamento de cada retângulo ou a conversão semântica. A ferramenta agora emite separadamente as coordenadas dos candidatos raster dessa página para comparar com a inspeção visual.

**Limite do progresso:** um exemplo real de página foi visualmente examinado, mas não completamos revisão/transformação de fórmulas, diagramas e tabelas. O relatório não atribui 113 conversões como corretas, e a issue #8 permanece aberta até as validações de exemplos representativos.

### Correspondência de três fotografias verificada em execução real

A [execução #46220281669](https://github.com/IgorMoraesTech/big-data-enade-grupo6/actions/runs/46220281669) executou o detector atualizado e identificou **exatamente 3 registros raster na página física 3 de Enfermagem**, todos com o ID candidato da questão objetiva 01. As regiões detectadas coincidem com a inspeção visual da página: duas fotografias acima, lado a lado, e uma centralizada abaixo. Arquivo detalhado de evidência: `evidence/media_enfermagem_2023_p3.json`.

| Região observada no PDF | Retângulo em pontos PDF [x0, y0, x1, y1] | ID de mídia |
|---|---|---|
| Fotografia superior esquerda | [33.25, 169.53, 279.97, 280.65] | `17634deaeae2908f01bc` |
| Fotografia superior direita | [286.95, 169.53, 533.67, 281.61] | `58c5e08b70750ac4c2eb` |
| Fotografia inferior central | [122.08, 328.32, 444.85, 474.94] | `f66a5e114bb9777c7428` |

**Validação manual limitada:** existência, quantidade e localização visual dos elementos na página oficial foram conferidas. **Não** foram validados significados exatos das fotografias, legendas digitais, substituição por descrição acessível ou conversão de fórmulas/diagramas. A ferramenta conserva `conversion_verified=false` e `human_revisions_recorded=0` porque essa inspeção de presença **não é** revisão da qualidade da extração textual ou de conversões semânticas.


## Continuação #8: validação estrutural de propostas (não prova fidelidade)

O novo script `scripts/validate_media_conversions.py` recebe o inventário produzido na auditoria oficial, os dois PDFs locais originais e propostas explícitas em JSON. Verifica SHA-256, número de páginas, URL institucional, ID de mídia, página física, retângulo dentro da página, unicidade e um subconjunto conservador de sintaxes de saída.

Exemplo *fictício* de proposta JSON (substituir pelo ID real de mídia na auditoria e pelo conteúdo efetivamente transcrito após revisão): `[{"course":"Enfermagem","media_id":"ID_REAL","format":"markdown","content":"| A | B |\n| --- | --- |\n| 1 | 2 |"}]`.

Comandos, após obter PDFs pelo fluxo oficial da #7 e inventário pela #73:

```bash
python -m scripts.validate_media_conversions \
  --audit data/output/media_oficial_2023.json \
  --proposals data/output/proposals.json \
  --pdf-enfermagem data/raw/2023_PV_enfermagem.pdf \
  --pdf-fisioterapia data/raw/2023_PV_fisioterapia.pdf \
  --output data/output/media_proposals_checked.json
python -m pytest -q tests/test_validate_media_conversions.py
```

- Tabelas: Markdown retangular com cabeçalho e separador; células mescladas ainda exigem correção humana.
- Fórmulas: LaTeX proposto para texto matemático, sem alegar equivalência semântica por apenas checar delimitadores.
- Diagramas: o formato Mermaid limitado a flowchart LR/TD/TB e setas simples pode ser proposto a partir de imagem raster, **mas não transforma fotografias em fluxogramas** nem prova relações.
- Imagens não conversíveis podem ser marcadas `preserve_original`. O script não publica conteúdo convertido na busca.
- Mesmo quando as verificações passam, a saída permanece `structural_validation_only`, `pending_visual_fidelity_review`, `conversion_verified=false` e zero conversões oficiais verificadas. A revisão visual da página original e a associação semântica questão/mídia continuam obrigatórias.
- Testes unitários usam PDFs **sintéticos**. Nenhuma conversão real adicional foi afirmada; as 113 detecções oficiais da PR #73 continuam apenas candidatos, incluindo 98 heurísticas de tabela. Não houve LLM/OCR nesta etapa, custo de modelo zero e nenhuma taxa de erro de conversão real mensurada.

A issue #8 continua aberta até que transcrições reais sejam confrontadas visualmente com páginas e questões específicas. Não confundir com a amostra de 50 questões da #23.

### Primeiro caso real transcrito com limitação documentada

O arquivo [`evidence/media_table_enfermagem_2023_p1.md`](../evidence/media_table_enfermagem_2023_p1.md) registra uma transcrição **manual** para Markdown da tabela de distribuição das questões na **página física 1** do PDF oficial de Enfermagem 2023. Foram conferidos visualmente os rótulos, valores e agrupamentos. Como a tabela usa células mescladas para 25% e 75%, os valores foram repetidos em cada linha na normalização Markdown; portanto não existe fidelidade visual plena. **Essa página é de instruções, não uma questão**, e o exemplo ainda não atravessou o portão automatizado de candidatos — não promove os 98 possíveis candidatos a tabela à condição de tabelas verificadas. Outros exemplos oficiais em questões (fórmulas/diagramas) continuam pendentes.


## Conversão manual de gráfico real para Markdown — prova Enfermagem 2023, FG-03

A página física **5** do PDF oficial de Enfermagem 2023 foi conferida visualmente com a questão objetiva 03 e seu gráfico de **percentual de vacinação em crianças menores de 1 ano, 2017–2021**. Os sete imunizantes, cinco anos, metas e 35 valores foram transcritos manualmente para uma tabela Markdown em [evidence/media_vacinacao_enfermagem_2023_q03.md](../evidence/media_vacinacao_enfermagem_2023_q03.md). Fonte original: https://riep.inep.gov.br/bitstreams/c54c9655-3ffe-4b4d-a5cc-dc02785b7af5/download#page=5; SHA-256 esperado do PDF: 41d267263ed395bda17ac07543fe54cb2a76dfbbdb3777f0da3d1a057176d0cc.

O pós-processador **opcional** scripts/apply_curated_visual.py exige o PDF verdadeiro com hash correto, a URL institucional exata, curso/ano/seção/número/tipo corretos e página física 5. Somente então anexa a tabela ao campo context da questão 03 de Enfermagem. No caso específico documentado na auditoria manual de 50 questões, também remove do final da alternativa E os rótulos do gráfico incorporados após a frase de encerramento, rejeitando caudas que não pareçam conteúdo gráfico. Não modifica respostas, IDs, fontes, outras questões nem o extrator do Álvaro. O arquivo original permanece intacto.

### Reprodução com o PDF real

Com ambos os PDFs oficiais em data/raw e as dependências instaladas:

    python -m scripts.verify_official_pipeline --output data/output/questoes_com_gabarito.jsonl --report data/output/auditoria_integracao_2023.json
    python -m scripts.apply_curated_visual --input data/output/questoes_com_gabarito.jsonl --output data/output/questoes_com_grafico_validado.jsonl --pdf data/raw/2023_PV_enfermagem.pdf --report data/output/auditoria_midia_verificada.json
    python -m pytest -q tests/test_apply_curated_visual.py

Para publicar os JSONL gerados **no host** depois de subir o Compose, usar um bind mount somente do diretório de saída, pois o Dockerfile não inclui data/output:

    docker compose run --rm -v "$PWD/data/output:/app/data/output:ro" api python -m scripts.produce data/output/questoes_com_grafico_validado.jsonl

O workflow manual **Actions → Auditar pipeline oficial ENADE 2023 (manual)** também aplica esta única conversão após a verificação das 80 questões, e publica apenas relatórios JSON, sem publicar o texto integral das questões.

**Escopo e limites:** este é um caso **manual** de tradução de gráfico de barras para tabela Markdown; não é OCR, LLM nem conversor generalizado de diagramas. O custo de LLM por execução é zero. A correspondência exata com a figura foi conferida para Enfermagem FG-03 apenas; não equivale à validação de outros gráficos ou dos 80 itens, nem altera retrospectivamente a taxa 44/50 da revisão original. A questão #8 continua aberta até existirem exemplos adicionais e validação de fórmulas/diagramas em situações representativas.
