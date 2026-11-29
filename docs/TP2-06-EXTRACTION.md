# TP2-06 — Extração e segmentação das questões ENADE

## Objetivo

Extrair questões das provas oficiais do ENADE para JSONL, classificando questões objetivas e discursivas e preservando o enunciado, o texto-base, as alternativas e a localização física no PDF original.

A implementação reutiliza `scripts/extract_pdf.py` e o contrato `Question` definido em `app/schema.py`. A leitura das provas é feita com PyMuPDF.

## Execução

Na raiz do repositório, com o ambiente virtual ativado e as dependências instaladas:

```bash
python -m scripts.extract_enade
```

O comando lê `data/manifest.csv`, seleciona os registros cujo tipo é `prova`, localiza os PDFs em `data/raw/` e gera:

```text
data/output/questoes.jsonl
```

Para processar somente um curso:

```bash
python -m scripts.extract_enade --course Enfermagem
```

É possível informar mais de um curso repetindo `--course`:

```bash
python -m scripts.extract_enade --course Enfermagem --course Fisioterapia
```

Os caminhos podem ser sobrescritos:

```bash
python -m scripts.extract_enade --manifest data/manifest.csv --raw-dir data/raw --output data/output/questoes.jsonl
```

O diretório `data/output/` é ignorado pelo Git. Os arquivos gerados são artefatos locais, não código-fonte versionado.

## Formato e validação

Cada linha do JSONL representa uma questão e é validada com `Question.model_validate_json` antes da gravação. O processo interrompe a geração se encontrar uma prova ausente, alternativas A-E incompletas em uma questão objetiva, identificadores duplicados ou registro incompatível com o schema.

Campos principais:

- `id`: identificador determinístico baseado em `stable_question_id`.
- `year`, `area`, `course` e `section`: metadados presentes no manifesto ou identificados na prova.
- `number`: número impresso da questão.
- `question_type`: `objective` ou `discursive`.
- `statement`: enunciado e comando da questão.
- `context`: texto-base ou caso clínico quando a separação pode ser identificada com segurança; quando não há limite confiável, o conteúdo permanece em `statement`.
- `alternatives`: alternativas A-E para questões objetivas; objeto vazio para discursivas.
- `answer`: `null`, pois o extrator não interpreta gabaritos.
- `competencies` e `knowledge_objects`: listas vazias, pois não são inferidas.
- `source_pdf`: URL oficial registrada no manifesto.
- `source_pages`: páginas físicas do PDF, incluindo todas as páginas identificadas como parte da questão.

O contrato atual de `stable_question_id` não recebe o tipo da questão. Para evitar colisão entre a discursiva 01 e a objetiva 01 da Formação Geral, o identificador da discursiva é derivado deterministicamente do hash retornado por `stable_question_id`, acrescentando o namespace `discursive` antes do hash final. O campo `number` continua representando o número impresso no PDF.

## Segmentação

O extrator identifica os marcadores `QUESTÃO NN` e `QUESTÃO DISCURSIVA NN`. Questões objetivas são publicadas somente quando as cinco alternativas A-E são encontradas. Questões discursivas são reconhecidas pelo marcador explícito e classificadas pela seção impressa na página (`FORMAÇÃO GERAL` ou `COMPONENTE ESPECÍFICO`).

O campo `context` é separado do comando por padrões textuais comuns em instruções de prova, incluindo comandos iniciados por “Acerca de”. O enunciado resultante mantém as afirmações I–IV e o comando final. Quando a separação não é segura, o texto não é descartado: permanece em `statement`.

A leitura de páginas com colunas usa os blocos e suas coordenadas para agrupar a coluna esquerda antes da direita quando há evidência de sobreposição vertical entre colunas. Nas páginas sem esse padrão, permanece a ordenação textual padrão do PyMuPDF. Rodapés isolados com nome do curso e número físico são descartados antes da segmentação.

A origem é obtida diretamente de `url_oficial` no manifesto. As páginas são numeradas a partir de 1, conforme a posição física no PDF, e a segmentação considera o intervalo até o próximo marcador de questão. Isso permite registrar questões que atravessam mais de uma página.

## Testes

Testes unitários com PDFs sintéticos:

```bash
python -m pytest -q tests/test_extract_pdf_objective.py tests/test_extract_pdf_types.py tests/test_extract_enade.py tests/test_extract_enade_real.py
```

Suíte completa:

```bash
python -m pytest -q
```

A suíte sintética verifica formatos de alternativas, classificação objetiva/discursiva, separação de contexto, identificação de seção, prevenção de colisão de IDs, validação do JSONL e questões distribuídas em mais de uma página. Também há regressões para o comando “Acerca do...” e para rodapés isolados. `test_extract_enade_real.py` executa uma verificação de integração nas duas provas oficiais quando os PDFs estão disponíveis; em CI sem os arquivos locais, o teste é ignorado. A integração verifica especificamente as questões objetivas 02 de ambos os cursos e a questão 34 de Fisioterapia, que usa duas colunas.

## Resultado de referência no manifesto disponível

Na execução sobre os PDFs de Enfermagem e Fisioterapia da edição 2023 presentes em `data/raw/`, o extrator produziu:

| Curso | Objetivas | Discursivas | Total |
|---|---:|---:|---:|
| Enfermagem | 38 | 2 | 40 |
| Fisioterapia | 38 | 2 | 40 |
| **Total** | **76** | **4** | **80** |

As 80 linhas passaram por `Question.model_validate_json`, e os identificadores gerados foram únicos. O resultado é específico aos dois PDFs disponíveis no manifesto; não representa cobertura integral do ENADE.

## Revisão manual e limitações

A amostra revisada visualmente e suas observações estão registradas em `evidence/extraction_review.csv`. A revisão inclui questões discursivas 01 e 02 de ambos os cursos, a questão objetiva 04 de Fisioterapia e a questão objetiva 15 de Enfermagem.

A extração textual ainda pode manter artefatos de espaçamento presentes no texto interno do PDF, como palavras divididas (`Artifi cial`, `generati va`). Não é aplicada uma junção automática genérica dessas partes, pois ela poderia alterar palavras legítimas; a normalização exige validação linguística e comparação com a página original. Não há OCR nem interpretação automática de imagens, gráficos ou tabelas; elementos visuais podem exigir revisão ou tratamento específico. A questão 34 de Fisioterapia tem seu texto em colunas reordenado, mas a figura radiográfica mencionada no enunciado não é incorporada ao JSONL. A separação entre `context` e `statement` continua heurística e deve ser revisada em novos layouts.

O extrator não determina respostas corretas, anulações, competências ou objetos de conhecimento. Esses campos permanecem `null` ou vazios e não devem ser preenchidos por inferência. A validação de schema comprova estrutura, não fidelidade semântica integral: a revisão manual continua necessária antes de usar as questões em produção.

Na execução de correção sobre os dois PDFs oficiais de 2023, foram mantidos 80 registros (76 objetivas e 4 discursivas), todos validados pelo schema. Os testes específicos da extração finalizaram com `10 passed`. A questão 02 de ambos os cursos agora mantém “Acerca do saneamento básico...” e as afirmações I–IV no `statement`, sem incorporar o nome do curso à alternativa E. A questão 34 de Fisioterapia mantém o caso clínico no `context`, o comando e as afirmações no `statement`, e as alternativas A–E separadas.

O CSV de revisão manual continua registrando seis questões conferidas visualmente. Os novos casos de regressão automatizados não são contabilizados como revisão manual. Portanto, a amostra de 50 questões da avaliação de qualidade (RNF03/issue #23) permanece pendente.

O arquivo `sample/real_questions.jsonl` existente é preservado e não é sobrescrito pelo processo de extração. Ele continua sendo a amostra pequena previamente transcrita e revisada para integração.


## Objetos de conhecimento verificados (RF05 — catálogo mínimo)

O extrator principal mantém `competencies` e `knowledge_objects` vazios, porque uma palavra mencionada em uma prova **não autoriza atribuir automaticamente uma competência oficial**. Uma etapa opcional posterior, `scripts/annotate_official_topics.py`, adiciona somente **três objetos de conhecimento** conferidos visualmente em questões reais da prova de Enfermagem 2023. O catálogo versionado em `evidence/official_topics_2023.csv` fixa ano, curso, seção, número, página física, URL oficial, trecho presente no enunciado e nome do objeto:

- Q01, p.3: “Segurança alimentar” (o texto menciona “insegurança alimentar”);
- Q02, p.4: “Saneamento básico” (tema explícito no enunciado);
- Q03, p.5: “Vacinação infantil” (mencionada no texto e no gráfico).

O código valida **correspondência exata de URL e página, identificação da questão e trecho presente no texto extraído**, além de rejeitar duplicatas. Questões não correspondentes ficam intactas; a execução repetida é idempotente. Não há LLM, custo por token ou competências inferidas. **Não considerar RF05 integralmente atendido:** são 3 questões de 80 registros, sem classificação completa por competências ou validação de associação entre conteúdos e habilidades das diretrizes.

Depois da auditoria oficial e da conversão validada do gráfico (ver docs/TP2-08-MIDIAS.md):

    python -m scripts.annotate_official_topics --input data/output/questoes_com_grafico_validado.jsonl --output data/output/questoes_com_topicos_validados.jsonl --report data/output/auditoria_topicos_validados.json
    python -m pytest -q tests/test_annotate_official_topics.py

O fluxo **Actions → Auditar pipeline oficial ENADE 2023 (manual)** também verifica essa etapa em cada PR que modifica seus arquivos relevantes. Só considerar o processamento com PDFs reais confirmado depois de CI bem-sucedido, que publica apenas contagens e relatórios de auditoria.


## Pós-processamento pontual de cinco falhas auditadas (RNF03)

O CSV `evidence/validation_50_reviewed.csv` produzido pelo Álvaro documenta seis registros com divergências. A correção isolada da Enfermagem FG-03 foi validada pelo workflow oficial e está em `scripts/apply_curated_visual.py`. Os outros **cinco casos** foram implementados num **pós-processador opcional** `scripts/repair_reviewed_2023.py`, sem modificar o extrator principal:

| Questão | Falha documentada | Ação restrita |
| --- | --- | --- |
| Enfermagem FG-01 e Fisioterapia FG-01, p.3 | Legenda da fotografia da FAO e conector PORQUE deslocados para depois da alternativa E | Restaurar conector entre afirmações I/II, preservar legenda em `context` e limpar somente a cauda comprovada da alternativa E |
| Fisioterapia FG-03, p.5 | Rótulos do gráfico de vacinação associados incorretamente à alternativa E | Remover texto espúrio após o fechamento verificado, com referência explícita à imagem original |
| Enfermagem CE-35, p.36 | Eixos e rótulos do gráfico de IMC associados incorretamente à alternativa E | Preservar resposta e indicar a localização do gráfico no PDF; não inventar equivalência semântica |
| Fisioterapia CE-27, p.28 | Rótulos de pulso elétrico anexados à alternativa E | Idem; não confundir legenda de gráfico com resposta |

Todas as regras exigem **URL exata da prova no RIEP, ano, curso, seção, número, tipo, página física, fechamento reconhecível da alternativa E e marcadores característicos da cauda inválida**. Divergências impedem escrita do arquivo; o original permanece intacto. Não se modifica gabarito, ID, outras alternativas ou questões não previstas. A etapa é idempotente.

Após `scripts.apply_curated_visual`, executar:

    python -m scripts.repair_reviewed_2023 --input data/output/questoes_com_grafico_validado.jsonl --output data/output/questoes_com_artefatos_revisados.jsonl --report data/output/auditoria_reparo_extracao.json
    python -m pytest -q tests/test_repair_reviewed_2023.py

O workflow oficial executa o mesmo pós-processamento com os PDFs reais e publica **contagens**, não os documentos integrais. Este reparo **não** reclassifica automaticamente os 44/50 da amostra original como 50/50; nova avaliação manual independente seria necessária. As figuras dos três casos com gráficos ainda exigem consulta às páginas originais.
