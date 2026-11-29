# ENADE Search — Buscador de Questões

[![Python checks](https://github.com/IgorMoraesTech/big-data-enade-grupo6/actions/workflows/python.yml/badge.svg?branch=main)](https://github.com/IgorMoraesTech/big-data-enade-grupo6/actions/workflows/python.yml)

Plataforma experimental de ingestão, indexação e pesquisa de questões do Exame Nacional de Desempenho dos Estudantes (ENADE). O sistema transforma provas em registros estruturados, processa eventos com Kafka e disponibiliza consultas por meio de uma API REST e de uma interface web.

## Funcionalidades

- Pesquisa full-text em português, filtros combináveis, paginação e destaque de resultados.
- Rastreabilidade por URL do PDF e páginas de origem.
- Seleção de questões com exportação em PDF e JSON.
- Cache de consultas e sessões com Redis.
- Autenticação LDAP com autorização por perfil no backend.
- Indexação idempotente, reprocessamento e fila de mensagens inválidas (DLQ).
- Renderização de um subconjunto de Markdown, LaTeX/MathML e diagramas Mermaid.

## Arquitetura

```mermaid
flowchart LR
    PDF[PDFs oficiais] --> P[Extração e produtor Python]
    P --> K[Kafka]
    K --> C[Consumidor]
    C --> E[(Elasticsearch)]
    C --> D[Kafka DLQ]
    W[Cliente web] <--> A[FastAPI]
    A <--> E
    A <--> R[(Redis)]
    C --> R
    A <--> L[OpenLDAP]
```

| Tecnologia | Responsabilidade |
| --- | --- |
| Python 3.12, PyMuPDF e Pydantic | Extração e validação dos documentos |
| Apache Kafka 3.9.1 (KRaft) | Mensageria e tratamento de erros |
| Elasticsearch 8.17.9 | Indexação, relevância e agregações |
| FastAPI | API REST e OpenAPI |
| Redis 7.4 | Cache, sessões e seleção de questões |
| OpenLDAP | Autenticação dos usuários |
| HTML, CSS e JavaScript | Interface web |
| Docker Compose | Orquestração local |

## Início rápido

### Pré-requisitos

- Git, Docker Engine (ou Docker Desktop) e Docker Compose v2.
- Aproximadamente 4–6 GB de memória disponíveis para os serviços.
- Acesso à internet para baixar imagens e dependências.
- Python 3.12+ apenas para executar scripts e testes diretamente no host.

> **Segurança:** o Compose padrão destina-se exclusivamente a desenvolvimento local em ambiente privado. Não publique as portas nem utilize credenciais reais neste ambiente.

### Instalação

```bash
git clone https://github.com/IgorMoraesTech/big-data-enade-grupo6.git
cd big-data-enade-grupo6
cp .env.example .env
docker compose up --build -d
```

No Windows PowerShell, use `Copy-Item .env.example .env` no lugar de `cp`. Se já houver um arquivo `.env` configurado, preserve-o.

Verifique a inicialização dos serviços:

```bash
docker compose ps
curl -fsS http://localhost:8000/ready
```

No PowerShell, utilize `curl.exe`. Repita a verificação de prontidão caso os serviços ainda estejam inicializando. O serviço `init-index` cria o índice e termina após a inicialização; não precisa permanecer em execução.

| Recurso | Endereço |
| --- | --- |
| Aplicação web | http://localhost:8000 |
| Swagger UI | http://localhost:8000/docs |
| OpenAPI | http://localhost:8000/openapi.json |
| Saúde da API | http://localhost:8000/health |
| Prontidão (Elasticsearch e Redis) | http://localhost:8000/ready |

### Carregar dados de exemplo

O índice começa vazio em uma instalação nova. Para publicar duas questões transcritas de provas oficiais de Enfermagem e Fisioterapia (2023):

```bash
docker compose exec api python -m scripts.produce sample/real_questions.jsonl
docker compose logs --tail=30 indexer
```

Aguarde a indexação e pesquise por `ética` na interface. Os registros incluem metadados e referências às provas de origem. A publicação é assíncrona; a confirmação do produtor não garante visibilidade imediata na busca.

Há também um exemplo **fictício**, destinado aos testes de integração:

```bash
docker compose exec api python -m scripts.produce sample/example_question.json
```

## Configuração

As variáveis de ambiente estão em [`.env.example`](.env.example). Os valores padrão utilizam os nomes dos serviços na rede Docker.

| Variável | Valor padrão |
| --- | --- |
| `KAFKA_BOOTSTRAP_SERVERS` | `kafka:9092` |
| `KAFKA_TOPIC` | `enade-questions` |
| `KAFKA_DLQ_TOPIC` | `enade-questions-dlq` |
| `KAFKA_GROUP_ID` | `enade-indexer` |
| `ELASTICSEARCH_URL` | `http://elasticsearch:9200` |
| `ELASTICSEARCH_INDEX` | `enade-questions-v1` |
| `REDIS_URL` | `redis://redis:6379/0` |
| `REDIS_CACHE_TTL` | `60` segundos |
| `LDAP_URL` | `ldap://ldap:389` |

Não versione o arquivo `.env` nem segredos. Alterar apenas o protocolo Kafka no arquivo de ambiente não habilita Kerberos.

## Uso da API

Exemplo de pesquisa textual:

```bash
curl -G http://localhost:8000/api/questions --data-urlencode "q=ética" --data-urlencode "year=2023"
```

A resposta contém resultados paginados e o indicador `cache_hit`. Repetir uma consulta ainda válida permite verificar o cache. Os filtros disponíveis são `year`, `course`, `area`, `section`, `question_type` e `competency`.

| Método e rota | Descrição |
| --- | --- |
| `GET /api/questions` | Busca e filtros |
| `GET /api/stats/courses` | Distribuição por curso |
| `GET /api/stats/competencies` | Agregação por competência e ano |
| `GET /api/cart` | Seleção atual |
| `POST /api/questions/{question_id}/cart` | Adicionar questão |
| `DELETE /api/questions/{question_id}/cart` | Remover questão |
| `GET /api/cart/export.pdf` | Exportar seleção em PDF |
| `GET /api/cart/export.json` | Exportar seleção em JSON |
| `POST /api/auth/login` | Autenticar via LDAP |
| `GET /api/auth/me` | Consultar sessão |
| `POST /api/auth/logout` | Encerrar sessão |

### Autenticação e autorização

O OpenLDAP local é inicializado com contas de teste definidas em [`infra/ldap/bootstrap.ldif`](infra/ldap/bootstrap.ldif). Elas são exclusivamente demonstrativas e não devem ser reutilizadas fora do laboratório.

A pesquisa e a seleção pública não retornam gabaritos. As rotas abaixo exigem sessão com perfil de professor:

- `GET /api/professor/questions/{question_id}/answer`
- `GET /api/professor/stats/courses`
- `GET /api/professor/cart/export.pdf`
- `GET /api/professor/cart/export.json`

Uma requisição sem sessão recebe HTTP 401; um estudante autenticado recebe HTTP 403; um professor autorizado pode acessar o recurso. A interface permite testar a rota de estatísticas protegida pelo painel de conta. Gabaritos e exportações com respostas estão disponíveis pelas rotas protegidas da API.

A documentação interativa completa está no [Swagger local](http://localhost:8000/docs).

## Ingestão do acervo

O [manifesto](data/manifest.csv) cataloga os documentos oficiais do recorte atual. Os PDFs baixados e os JSONL gerados são armazenados localmente em `data/raw/` e `data/output/`, respectivamente, e não fazem parte do clone.

Para preparar as dependências no host (Bash):

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

No Windows PowerShell, a ativação é `.\.venv\Scripts\Activate.ps1`.

Para reproduzir a auditoria de extração e associação dos gabaritos:

```bash
python -m scripts.download_enade --catalog data/output/download_catalog.csv
python -m scripts.verify_official_pipeline
```

Os downloads dependem da disponibilidade das fontes oficiais. Consulte o [guia de ingestão](docs/INGESTION.md), a [auditoria oficial](docs/TP2-07-INTEGRACAO-OFICIAL.md) e o [workflow de processamento](.github/workflows/official-pipeline-verification.yml) para reproduzir também a conversão visual pontual, os reparos de extração e o enriquecimento temático. Revise os registros antes da publicação.

Para enviar um JSONL revisado ao Kafka, monte o diretório de saída no container (Bash; ajuste o caminho conforme o arquivo gerado):

```bash
docker compose run --rm -v "$PWD/data/output:/app/data/output:ro" api python -m scripts.produce data/output/questoes_com_gabarito.jsonl
```

## Desenvolvimento e testes

```text
app/         API, autenticação, cache, consumidor e contrato de dados
frontend/    Interface web e renderizador de conteúdo
scripts/     Extração, ingestão, auditoria e testes de integração
data/        Manifesto e dados de referência
sample/      Dados para execução inicial
infra/       Configurações LDAP e laboratório Kerberos
tests/       Testes automatizados
docs/        Arquitetura, relatórios e documentação técnica
evidence/    Evidências e resultados experimentais
.github/     Workflows de integração contínua
```

Com o ambiente Python preparado:

```bash
python -m pytest -q
docker compose config --quiet
```

Com o Compose em execução e as duas questões transcritas publicadas:

```bash
python -m scripts.smoke_real_questions
```

Para os testes LDAP, publique também o exemplo fictício antes de executar `python -m scripts.smoke_ldap`. Os demais procedimentos estão no [guia de validação](docs/VALIDATION.md). Consulte as execuções no [GitHub Actions](https://github.com/IgorMoraesTech/big-data-enade-grupo6/actions).

Para investigar falhas ou encerrar o ambiente:

```bash
docker compose logs --tail=100 api indexer
docker compose down
```

O comando `down` preserva os volumes nomeados. Utilize `down -v` somente se quiser excluir os dados persistidos do laboratório.

## Avaliação experimental

| Indicador | Resultado |
| --- | --- |
| Acervo catalogado | 8 PDFs de dois cursos, edição 2023 |
| Registros extraídos | 80 (76 objetivas e 4 discursivas) |
| Revisão humana de extração | 44/50 integralmente corretos (88%) |
| p95 em consultas repetidas | 3,325 ms |
| p95 com termos distintos | 14,358 ms |
| Taxa de acertos do cache (consultas repetidas) | 96,67% |
| Recuperação do consumidor (lote sintético) | Lag 80 → 0; 80 documentos em 6,983 s |

Resultados obtidos em ambiente controlado, com 30 requisições sequenciais por cenário de busca. Os termos pesquisados diferem entre os cenários, portanto não isolam o efeito do cache. A recuperação usa carga sintética e inclui reinício e verificação. A taxa de extração de 88% precede seis reparos pontuais e não foi recalculada por nova revisão humana.

Detalhes, percentis completos e limitações metodológicas: [métricas](docs/TP2-24-METRICS.md) e [validação de 50 questões](docs/VALIDACAO_50.md).

## Estado e limitações

- Cobertura restrita a Enfermagem e Fisioterapia de 2023; não representa o acervo histórico integral.
- Extração heurística e classificação temática parcial. A conversão de mídia complexa não é generalizada.
- Topologia local com um broker Kafka, um nó Elasticsearch, um shard e zero réplicas; sem alta disponibilidade.
- O [laboratório Kerberos](docs/TP2-21-KERBEROS.md) demonstra Kafka SASL/GSSAPI em ambiente isolado. O pipeline principal ainda não possui autenticação mútua entre serviços; utiliza Kafka PLAINTEXT, Elasticsearch sem autenticação e LDAP sem TLS. Não é adequado a produção ou exposição pública.

## Documentação

- [Arquitetura e decisões](docs/ARCHITECTURE.md)
- [Contrato de dados](docs/SCHEMA.md)
- [Ingestão](docs/INGESTION.md)
- [Validação](docs/VALIDATION.md)
- [Conversão de mídias](docs/TP2-08-MIDIAS.md)
- [Artigo técnico — modelo SBC](docs/artigo_sbc_tp2.tex)
- [Compilação do artigo](docs/ARTIGO_SBC_LEIA-ME.md)

## Autores

Projeto desenvolvido pelo Grupo 6 na disciplina de Big Data do curso de Sistemas de Informação da UniCatólica, sob orientação do Prof. Me. Décio Aguiar.

José Igor Moraes da Silva · Álvaro da Silva de Moura · Maria Sharon Silva Oliveira · Jonas Miguel de Oliveira Costa · Pedro Henrique Holanda de Oliveira Bezerra.
