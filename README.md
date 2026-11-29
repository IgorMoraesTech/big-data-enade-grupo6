# Buscador de Questões ENADE — Grupo 6

Projeto acadêmico da disciplina de Big Data, do curso de Sistemas de Informação da UniCatólica. O protótipo permite estruturar questões do ENADE, indexá-las e realizar buscas interdisciplinares, com cache, seleção de questões, exportação e autenticação por perfil.

## Arquitetura

```mermaid
flowchart LR
    PDF[PDFs oficiais] --> PY[Python / JSON]
    PY --> K[Apache Kafka]
    K --> C[Consumidor]
    C --> E[Elasticsearch]
    E --> A[FastAPI]
    A <--> R[Redis]
    A <--> W[Interface web]
    A <--> L[OpenLDAP]
```

| Componente | Responsabilidade |
| --- | --- |
| Python / PyMuPDF / Pydantic | Extração e validação de questões |
| Apache Kafka (KRaft) | Transporte de mensagens e fila de erros (DLQ) |
| Elasticsearch | Indexação, pesquisa full-text PT-BR, filtros e agregações |
| FastAPI | API REST e documentação OpenAPI |
| Redis | Cache de consultas, sessões e seleção de questões |
| OpenLDAP | Autenticação dos perfis estudante e professor |
| HTML, CSS e JavaScript | Interface de busca e exportação |
| Docker Compose | Execução reproduzível em laboratório |

## Funcionalidades

- Busca textual interdisciplinar, filtros, paginação e destaque dos termos encontrados.
- Rastreabilidade de questões por PDF e página de origem.
- Seleção de questões e exportação em PDF ou JSON.
- Cache Redis com TTL de 60 segundos por padrão e invalidação por versão do índice.
- Login LDAP e autorização de rotas do professor (401 sem sessão, 403 para estudante e 200 para professor).
- Indexação idempotente, retomada após reinício do consumidor e encaminhamento de mensagens inválidas à DLQ.
- Renderização limitada de conteúdos estruturados em Markdown, LaTeX/MathML e Mermaid.

## Como executar

**Pré-requisitos:** Docker Engine, Docker Compose v2, acesso à internet e cerca de 4–6 GB de RAM livres. Para scripts no host, Python 3.12+.

```bash
git clone https://github.com/IgorMoraesTech/big-data-enade-grupo6.git
cd big-data-enade-grupo6
test -f .env || cp .env.example .env
docker compose up --build -d
docker compose ps
curl -fsS http://localhost:8000/health
curl -fsS http://localhost:8000/ready
```

No PowerShell, substitua a linha de criação do arquivo de ambiente por `if (!(Test-Path .env)) { Copy-Item .env.example .env }`. Se a API ainda não estiver pronta, aguarde os serviços e consulte `docker compose logs init-index`.

- Interface: <http://localhost:8000>
- Swagger: <http://localhost:8000/docs>

### GitHub Codespaces

No repositório, selecione **Code → Codespaces → Create codespace on main**. Execute os comandos acima a partir de `test -f .env` (o repositório já estará clonado). Em **Ports**, encaminhe a porta **8000**, mantenha a visibilidade **Private** e selecione **Open in Browser**. Não exponha a infraestrutura à internet. Consulte a [documentação de encaminhamento de portas](https://docs.github.com/pt/codespaces/developing-in-a-codespace/forwarding-ports-in-your-codespace).

## Demonstração

### 1. Publicar duas questões oficiais transcritas

```bash
docker compose exec api python -m scripts.produce sample/real_questions.jsonl
docker compose logs --tail=20 indexer
```

O arquivo contém duas questões transcritas de Enfermagem e Fisioterapia, edição 2023. Aguarde a indexação e pesquise **ética** na interface. Experimente o filtro por curso, adicione questões à seleção e exporte PDF ou JSON. A busca pública não retorna o campo de gabarito.

### 2. Demonstrar cache

Repita a mesma consulta duas vezes em menos de 60 segundos. Em uma consulta ainda não armazenada, a API retorna `cache_hit: false`; na seguinte, `cache_hit: true`, caso o Redis esteja disponível. A interface também indica se houve uso de cache.

### 3. Demonstrar os perfis de acesso

Contas exclusivamente demonstrativas, sem uso em produção:

| Perfil | Usuário | Senha de laboratório |
| --- | --- | --- |
| Estudante | `estudante` | `demo123` |
| Professor | `professor` | `demo123` |

Clique em **Entrar**, autentique-se como estudante e acione **Testar acesso a estatísticas do professor**: a API retorna HTTP 403. Encerre a sessão, entre como professor e repita o teste: a rota retorna HTTP 200. O backend também disponibiliza gabaritos e exportações restritas para professores; a interface demonstra as estatísticas protegidas.

### 4. Processar PDFs oficiais

O manifesto cataloga oito documentos de Enfermagem e Fisioterapia de 2023. Consulte o [guia de ingestão](docs/INGESTION.md), a [auditoria oficial](docs/TP2-07-INTEGRACAO-OFICIAL.md) e o [tratamento de mídias](docs/TP2-08-MIDIAS.md) para reproduzir a extração, associação de gabaritos e reparos. O [workflow oficial](.github/workflows/official-pipeline-verification.yml) registra a sequência completa.

## Resultados experimentais

| Indicador | Resultado documentado |
| --- | --- |
| Documentos oficiais catalogados | 8 PDFs, dois cursos de 2023 |
| Questões estruturadas | 80 (76 objetivas e 4 discursivas) |
| Revisão manual | 44/50 registros integralmente corretos (88%) |
| p50 / p95 / p99, cenário repetido | 2,413 / 3,325 / 12,605 ms |
| p50 / p95 / p99, termos distintos | 11,184 / 14,358 / 18,698 ms |
| Hit rate no cenário repetido | 96,67% (29/30) |
| Recuperação do consumidor | Lag 80 → 0; 80 documentos sintéticos em 6,983 s |
| Taxa de drenagem observada | 11,456 documentos/s, incluindo reinício e verificação |

As medições de busca utilizaram 30 requisições sequenciais por cenário e termos diferentes entre os cenários; não isolam o efeito do cache. A recuperação usou dados sintéticos, não a vazão máxima de ingestão. Seis casos de extração receberam reparos após a revisão de 50 questões, sem nova taxa manual calculada.

Evidências: [métricas](docs/TP2-24-METRICS.md), [validação de 50 questões](docs/VALIDACAO_50.md), [auditoria oficial no CI](https://github.com/IgorMoraesTech/big-data-enade-grupo6/actions/runs/46230315970).

## Testes

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m scripts.smoke_real_questions
```

O último teste exige o Compose em execução e a amostra real publicada. Consulte [validação](docs/VALIDATION.md) para outros testes. O teste `scripts/smoke_ldap.py` exige a publicação prévia do exemplo fictício:

```bash
docker compose exec api python -m scripts.produce sample/example_question.json
python -m scripts.smoke_ldap
```

Resultados de integração e testes automatizados: [GitHub Actions](https://github.com/IgorMoraesTech/big-data-enade-grupo6/actions).

## Escopo e limitações

O projeto é um protótipo de laboratório. O acervo atual cobre dois cursos de 2023, não toda a série histórica (RF01). A extração é heurística, a classificação temática é parcial e a conversão de mídias complexas não é generalizada (RF04 e RF05). O ambiente padrão possui um broker Kafka, um nó Elasticsearch, um shard primário e nenhuma réplica do índice; não oferece alta disponibilidade.

Um [laboratório isolado de Kerberos](docs/TP2-21-KERBEROS.md) demonstrou autenticação real Kafka SASL/GSSAPI ([CI aprovado](https://github.com/IgorMoraesTech/big-data-enade-grupo6/actions/runs/46230809262)). A autenticação mútua entre todos os serviços do pipeline principal ainda não foi implementada (RF22). O Compose principal usa Kafka PLAINTEXT, Elasticsearch sem autenticação e LDAP sem TLS. **Não utilizar em produção nem expor as portas publicamente.** Não versionar credenciais privadas, tokens, keytabs ou arquivos `.env`.

## Documentação

- [Arquitetura e decisões técnicas](docs/ARCHITECTURE.md)
- [Contrato de dados](docs/SCHEMA.md)
- [Coleta e ingestão](docs/INGESTION.md)
- [Validação e reprodução](docs/VALIDATION.md)
- [Relatório técnico SBC (fonte LaTeX)](docs/artigo_sbc_tp2.tex)
- [Instruções de compilação do artigo](docs/ARTIGO_SBC_LEIA-ME.md)

## Equipe

Grupo 6 — Sistemas de Informação — UniCatólica.

- José Igor Moraes da Silva
- Álvaro da Silva de Moura
- Maria Sharon Silva Oliveira
- Jonas Miguel de Oliveira Costa
- Pedro Henrique Holanda de Oliveira Bezerra

Disciplina: Big Data. Docente: Prof. Me. Décio Aguiar.
