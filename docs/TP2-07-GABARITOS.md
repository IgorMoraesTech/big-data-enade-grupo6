# tp2-07 — associação de gabaritos definitivos

## referência e origem

as 38 respostas objetivas de **enfermagem** e as 38 de **fisioterapia** foram transcritas dos **gabaritos definitivos oficiais do inep, edição 2023**, para o arquivo `data/gabaritos_definitivos_2023.csv`.

- enfermagem: https://download.inep.gov.br/enade/provas_e_gabaritos/2023_GB_enfermagem.pdf
- fisioterapia: https://download.inep.gov.br/enade/provas_e_gabaritos/2023_GB_fisioterapia.pdf
- coleção do inep: https://www.gov.br/inep/pt-br/areas-de-atuacao/avaliacao-e-exames-educacionais/enade/provas-e-gabaritos/2023

o csv usa a **url do gabarito registrada no manifesto**, equivalente ao documento oficial catalogado pelo projeto, para impedir associações baseadas apenas no nome do curso.

## funcionamento

o script `scripts/enrich_answers.py` trabalha **depois da extração**, sem modificar a implementação do álvaro e sem sobrescrever o jsonl original. ele associa a chave de resposta a uma questão somente se:

1. o url `source_pdf` da questão é **exatamente** o url de uma prova no manifesto;
2. ano e curso correspondem aos metadados da prova;
3. ano, curso, modalidade e caderno apontam para um gabarito do mesmo grupo no manifesto;
4. o documento de gabarito do manifesto tem a url declarada no csv de respostas;
5. o número da objetiva é 1 a 38.

para um item objetivo, `A` a `E` representam alternativa correta. `X` representa **anulação confirmada** (nesse caso `answer=null` e `annulled=true`), enquanto `?` representa **resposta desconhecida** (`answer=null`, `annulled=false`). os gabaritos definitivos dos dois cursos do recorte 2023 usam apenas letras A–E; a lógica de `X` e `?` é verificada em fixtures **fictícias** e não indica anulações reais nesse recorte.

as questões discursivas 01 e 02 de cada curso aparecem com `***` no documento oficial, mas isso **não é alternativa nem indicação de anulação**. o script as mantém como `answer=null` e `annulled=false`, com resposta descritiva tratada pelo padrão de resposta separado, fora do escopo desta issue.

se não houver uma chave catalogada e verificada, o sistema **não inventa respostas**. divergências de metadados, gabarito incorreto ou respostas conflitantes geram erro em vez de publicação silenciosa.

## execução

após obter os pdfs e executar a extração da issue #6:

```bash
python -m scripts.extract_enade
python -m scripts.enrich_answers \
  --input data/output/questoes.jsonl \
  --output data/output/questoes_com_gabarito.jsonl
```

o arquivo de saída permanece em `data/output/` (fora do git) e está estruturado pelo schema `Question`. os registros podem ser publicados no kafka **após validação humana**:

```bash
python -m scripts.produce data/output/questoes_com_gabarito.jsonl
```

a busca pública permanece sem gabaritos (`app/search.py` exclui `answer`), e os endpoints do professor têm autenticação e autorização ldap implementadas em outras issues. **não publicar os dados de laboratório na internet**.

## testes e evidências

```bash
python -m pytest -q tests/test_enrich_answers.py
python -m pytest -q
```

os testes unitários verificam as 76 letras transcritas, quatro discursivas sem alternativa, associação por origem exata, falta de gabarito, colisão de ids, resposta conflitante, anulação e resposta desconhecida, duas variantes de caderno e escrita atômica. usam questões com texto **sintético**, embora as sequências de letras venham dos documentos oficiais citados. **não comprovam, por si sós, fidelidade das 80 questões extraídas dos pdfs**, nem substituem a revisão manual das 50 questões da issue #23.

limitações: não lê automaticamente tabelas/gráficos dos gabaritos em pdf e não processa padrões discursivos. a transcrição e a correspondência de respostas devem ser auditadas quando surgirem novas edições, cursos ou variantes.
