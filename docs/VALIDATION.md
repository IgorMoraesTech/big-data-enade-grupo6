# Roteiro de validação (somente resultados reais contam)

## Passo 1 — infraestrutura
```bash
cp .env.example .env
docker compose up --build -d
docker compose ps
docker compose logs --tail=100 indexer
curl http://localhost:8000/ready
```
Se `ready` retornar 503, investigar logs e serviços.

## Passo 2 — índice e produtor
```bash
docker compose run --rm api python -m scripts.create_index
docker compose run --rm api python -m scripts.produce sample/example_question.json
docker compose logs --tail=50 indexer
curl "http://localhost:8000/api/questions?q=etica"
curl "http://localhost:8000/api/questions?q=etica"
```
Verificar `total`, `cache_hit` (false/true) e o índice no Elasticsearch.
O exemplo é **fictício** e apenas valida integração.

### Verificação reproduzível de mapping e analisador PT-BR (issue #13)

Com o Elasticsearch pronto, execute:

```bash
docker compose run --rm api python -m scripts.smoke_elastic_analysis
```

O script cria um **índice descartável** com o mapping real de `scripts/create_index.py`, testa a resposta de `_analyze` para `ÉTICA`/`etica` e `profissional`/`profissionais`, indexa **um documento sintético** e consulta `moral` e `ética` para testar o sinônimo configurado. Também verifica `statement:text`, `course:keyword`, `year:integer`, um shard e zero réplicas. O índice temporário é removido em `finally` sem alterar o acervo ENADE.

O workflow Docker E2E executa o mesmo script. A saída `status: passed` demonstra somente o comportamento de análise observado em um Elasticsearch real da configuração de laboratório. **Não é validação de extração PDF, avaliação de corpus oficial nem métrica de qualidade da recuperação**.

`year` é um inteiro, e não uma data, porque o contrato guarda apenas o ano do exame; criar um campo `date` artificial não acrescentaria informação. A topologia 1 shard/0 réplicas minimiza recursos do protótipo, mas não oferece alta disponibilidade.

### Comprovação das agregações da API (issue #15)

Com Elasticsearch ativo, executar:

```bash
docker compose run --rm api python -m scripts.smoke_stats_aggregations
```

O teste integra os **endpoints reais FastAPI** `GET /api/stats/courses` e `GET /api/stats/competencies` a um **índice Elasticsearch temporário**, populado com **6 documentos fictícios** que variam curso, ano e competências múltiplas. Compara a distribuição por curso e o histograma por competência/ano com o conjunto de documentos conhecido e com contagens independentes retornadas pelo Elasticsearch via `count`. Inclui uma questão sem competências, que não deve aparecer nos buckets de competências. O índice de teste é removido ao final; não altera o acervo oficial e não atribui métricas ao ENADE real. O Docker E2E executa o mesmo teste.

### Carrinho e exportação por perfil (issue #19)

A busca, o carrinho e os arquivos `/api/cart/export.json` e `/api/cart/export.pdf` são públicos e **não incluem gabaritos**, mesmo com usuário professor autenticado. Para exportar a seleção com respostas há dois novos endpoints protegidos pelo **backend**:

- `GET /api/professor/cart/export.json` (JSON com campo `answer`, quando cadastrado).
- `GET /api/professor/cart/export.pdf` (PDF com gabarito, sinalizando como **não cadastrado** quando a resposta estiver ausente).

As rotas protegidas exigem sessão OpenLDAP válida com perfil `professor`: visitantes recebem **401**, estudantes recebem **403**, professores recebem **200**. As saídas protegidas usam `Cache-Control: no-store` e cookies de sessão `HttpOnly`. Gabaritos não cadastrados não são inventados. O carrinho permanece no Redis e segue limitado a 30 questões por sessão, por 24 horas.

Verificação automatizada:

```bash
pytest -q tests/test_cart.py
python scripts/smoke_ldap.py
```

O teste unitário usa dados **fictícios** e verifica o texto do PDF com PyMuPDF. O smoke LDAP exige o Docker Compose ativo, utiliza usuários do OpenLDAP de demonstração e confirma 401/403/200 contra os endpoints reais. **Não oferece segurança de produção:** LDAP sem TLS e Kerberos não implementado.

## Passo 3 — idempotência e falha
- Publicar o mesmo JSON duas vezes e verificar `_count` do índice.
- Interromper indexador, produzir novas mensagens, reiniciar e medir progresso.
- Publicar documento inválido (usando produtor separado) e verificar DLQ.
- Inspecionar offsets e lag de consumidor Kafka.
- Registrar comandos, timestamps, prints e saídas observadas.

### Verificação automatizada disponível

O workflow `.github/workflows/docker-e2e.yml` executa, em runner descartável:

- Kafka + Elasticsearch + Redis + API + LDAP reais no Docker Compose
- Reenvio da mesma questão fictícia para verificar contagem inalterada (idempotência)
- Parada do indexador, envio de novo evento e recuperação após reinício
- Payload inválido enviado à DLQ e continuidade de consumo
- Benchmark de **30 buscas sequenciais** com cache e sem reutilizar a mesma chave
- Publicação de **duas questões ENADE 2023** e verificação da busca `ética` em Enfermagem e Fisioterapia
- Ensaio controlado com **80 registros sintéticos** para medir backlog de offsets Kafka e tempo de drenagem após reinício

O ensaio de ingestão interrompe o serviço `indexer`, publica 80 eventos com IDs únicos pelo Kafka, consulta o `consumer lag` por partição com `kafka-consumer-groups.sh --describe`, reinicia o serviço e aguarda lag zero **e** visibilidade de todos os registros no Elasticsearch. O tempo de drenagem **inclui partida do container, polling e atualização do índice**, portanto `docs/s` é taxa observada de recuperação com carga sintética, não capacidade máxima sustentável ou vazão de extração dos PDFs. Resultado: `evidence/kafka-ingestion-lag.json` (apenas após execução bem-sucedida).

Evidências JSON são anexadas à execução GitHub Actions como artefato
`docker-integration-evidence` quando o job termina com sucesso. **Esses números
são medições do ambiente efêmero do GitHub Actions e de uma questão fictícia,
não resultados de escala com acervo ENADE real.** Não confundir req/s HTTP
com docs/s de indexação Kafka e não extrapolar esses resultados para produção.

Para executar o mesmo fluxo localmente, depois de subir o Compose e executar
`python scripts/smoke_e2e.py`, use:

```bash
python scripts/smoke_ldap.py
python scripts/smoke_recovery.py
python scripts/benchmark_search.py --query tecnologia --requests 30 --output evidence/benchmark-search.json
python scripts/benchmark_search.py --query tecnologia --requests 30 --cache-bust --output evidence/benchmark-no-cache.json
python scripts/smoke_real_questions.py  # depois de publicar sample/real_questions.jsonl
python scripts/benchmark_ingestion.py --count 80 --output evidence/kafka-ingestion-lag.json
```

## Passo 4 — acervo oficial
- Obter PDFs oficiais e construir manifesto.
- Rodar extrator em cada PDF com referência à URL oficial.
- Validar pelo menos 50 questões manualmente, incluindo metadados e gabaritos.
- Comparar cobertura com inventário completo, sem inferir 100% por amostra.
- Medir taxa de acerto, vazão docs/s e p50/p95/p99 de latências.

## Segurança (BLOQUEANTE para RF22–RF25)
- Configurar e testar LDAP e Kerberos de fato.
- Demonstrar 403 no backend com usuário estudante em rota restrita.
- A interface possui login visual LDAP de laboratório; não alegar segurança plena, pois LDAP não usa TLS e Kerberos permanece não implementado.

**Este arquivo é roteiro, não relatório de resultados executados.**
