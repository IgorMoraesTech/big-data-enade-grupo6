# Arquitetura do protótipo — TP2 ENADE (Grupo 6)

**Estado verificado em 28/11/2026, após o PR #66.** Esta topologia descreve o ambiente Docker Compose, **não produção**. Requisitos incompletos (acervo amplo, Kerberos entre serviços, conversão multimídia e validação de 50 questões) são explicitamente separados das funcionalidades testadas.

## Fluxo de dados, consulta e acesso

```mermaid
flowchart LR
  A[PDFs oficiais ENADE] --> B[Inventário e extrator PyMuPDF]
  B --> C[Questões JSONL estruturadas]
  C --> D[Enriquecimento de gabaritos por fonte]
  D --> E[Produtor Kafka]
  E --> K[(Kafka 1 broker KRaft)]
  K --> F[Consumer Python / commit manual]
  F --> ES[(Elasticsearch 1 nó)]
  F -. payload inválido .-> DLQ[(Kafka DLQ)]
  ES --> API[FastAPI busca e estatísticas]
  API <--> R[(Redis cache e carrinho)]
  API --> UI[Web HTML e JS]
  UI --> USER[Usuários visitantes / estudantes / professores]
  LDAP[(OpenLDAP de laboratório)] --> API
  KDC[Kerberos KDC: não implementado] -. requisito pendente .-> K
```

- A #6 extrai enunciados, alternativas, texto-base e páginas físicas; a #7 associa gabaritos **somente quando** prova e gabarito correspondem a entradas catalogadas. A #8 já inventaria mídia candidata para revisão, mas ainda não interpreta todos os gráficos/figuras com fidelidade.
- `scripts/produce.py` publica `Question` validada no tópico `enade-questions` com chave `id`. `app/consumer.py` valida novamente, indexa no Elasticsearch pelo ID determinístico, tenta invalidar o cache Redis por versão, e confirma o offset Kafka **depois** de indexar ou confirmar publicação no tópico DLQ `enade-questions-dlq`.
- A API `app/main.py` fornece busca, filtros, paginação e estatísticas; `app/search.py` utiliza Elasticsearch com analisador PT-BR e cache Redis. O cliente `frontend/index.html` usa o renderizador local `frontend/rich_content.js` para subconjunto de Markdown, LaTeX/MathML e diagramas simples.
- O carrinho em `app/cart.py` usa Redis e exporta JSON/PDF sem respostas para visitantes; rotas específicas de professor incluem gabaritos somente após autenticação/autorização no backend.
- `app/auth.py` faz login em OpenLDAP de laboratório, mantém sessões em Redis e controla acesso com perfil de estudante ou professor; a resposta **403 ao estudante** e acesso do professor foram verificados com usuários demonstrativos em Docker E2E.

## Contratos de dados

O modelo em `app/schema.py` (referência `docs/SCHEMA.md`) define `id`, `year`, `area`, `course`, `section` (FG/CE), `number`, `question_type`, `statement`, `context`, `alternatives`, `answer`, `annulled`, `competencies`, `knowledge_objects`, `source_pdf` e `source_pages`. Não há campos arbitrários: `Question` proíbe extras. Campos sem dados confirmados permanecem desconhecidos/nulos; não preencher com inferências sem fonte.

| Fluxo | Tópico/canal | Contrato e tratamento |
|---|---|---|
| Ingestão de questões | `enade-questions` | JSON com `Question`, chave determinística por questão, confirmação `acks=all` |
| Mensagens rejeitadas | `enade-questions-dlq` | JSON com `error` e `raw` (payload de origem), publicado antes de commitar o offset |
| Indexação | `enade-questions-v1` (padrão) | Mapping explícito; `_id=Question.id`; 1 shard, 0 réplicas |
| Busca/cache | Redis e Elasticsearch | Busca pública sem `answer`; cache versionado e TTL configurável |
| Seleção/autorização | Redis e LDAP | Carrinho com sessão; professor requer perfil validado no backend |

## Topologia e trade-offs

| Serviço | Implantação de laboratório | Limitação |
|---|---|---|
| Kafka 3.9.1 | **1 broker/controlador KRaft**, listeners PLAINTEXT/CONTROLLER, tópicos autocriados; `offsets.topic.replication.factor=1` | Sem quorum tolerante a falha de broker e sem HA; partições dependem do padrão quando o tópico é criado automaticamente, **não existe desenho explícito de paralelismo multi-broker** |
| Elasticsearch 8.17.9 | **1 nó**, 1 shard, 0 réplicas, security disabled | Economiza memória mas falha do nó deixa busca indisponível; não afirmar redundância |
| Redis 7.4 | Instância única com AOF | Cache e sessões sem cluster/sentinela, logo sem HA |
| OpenLDAP 1.5 | Diretório demonstrativo com TLS desativado | 401/403 e login validados, mas credenciais do laboratório não são adequadas à produção |
| FastAPI e indexador | Containers separados; indexador reinicia, reprocessa evento pendente por offset | At-least-once sob condições de laboratório, mas não elimina risco de perda de volumes/host nem garante HA |
| Volumes | `kafka-data`, `elastic-data`, `redis-data` | Persistência local, não backup/disaster recovery |

**Semântica de falha:** reentrega de evento pode ocorrer após indexação bem-sucedida e antes do commit Kafka. O ID estável permite que a reindexação sobrescreva o mesmo documento; isso é **idempotência observada**, não garantia de exactly-once em todas as falhas. Se o Elasticsearch falhar, o consumidor não avança silenciosamente; se a DLQ não confirmar entrega, o offset não é commitado. Os testes `scripts/smoke_recovery.py` induzem reinício, DLQ e reenvio em Docker real, porém não simulam perda física/host.

## Segurança e Kerberos

- **Funcional no laboratório:** login OpenLDAP, sessão e autorização com perfis; o backend bloqueia rotas docentes para estudante (403) e visitante (401).
- **Parcial:** o PR #64 centralizou a configuração de clientes Kafka com opção `SASL_SSL/GSSAPI` em `app/kafka_security.py`. Testes validam somente parâmetros, exigência de principal/keytab e preservação do modo padrão.
- **Não implementado / não comprovado:** KDC real, principals/keytabs operacionais, listener Kafka SASL/JAAS e handshake de autenticação mútua, Kerberos no Elasticsearch. O realm Kerberos nativo do Elasticsearch depende de compatibilidade e licenciamento; não afirmar RF22 cumprido.
- **Risco:** Kafka PLAINTEXT e `xpack.security.enabled=false` estão no Compose padrão. Nunca expor na Internet nem apresentar esse ambiente como segurança de produção. A configuração de clientes GSSAPI sozinha não autentica nada.
- Detalhes, condições e lacunas: `docs/TP2-21-KERBEROS.md`.

## Testes e evidências

- `.github/workflows/python.yml`: suíte Python e jornada de navegador Chromium com API **simulada**.
- `.github/workflows/docker-e2e.yml`: serviços Docker reais, busca e filtros, LDAP 401/403, Redis, Kafka→Elasticsearch, falhas/reinício/DLQ, métricas.
- Medições rastreáveis recentes e limites: `docs/TP2-24-METRICS.md` (PR #65).
- Amostra ENADE: o CI publica **duas questões transcritas de 2023**; isso não prova extração de 50 questões. A revisão manual de 50 permanece na #23.
- Gabaritos: `docs/TP2-07-GABARITOS.md`. Mídia: `docs/TP2-08-MIDIAS.md`.
- O pipeline não possui tolerância a perda de broker/host, nem validação integral do acervo. O relatório deve distinguir testes sintéticos, transcrição manual e PDFs oficiais, e declarar lacunas.

**Decisão do projeto:** priorizar consistência e demonstração reproduzível em laboratório de recursos limitados, sem alegar HA, Kerberos ou conversão multimídia plena. A exigência acadêmica integral continua condicionada aos requisitos pendentes, e não é substituída por este diagrama.
