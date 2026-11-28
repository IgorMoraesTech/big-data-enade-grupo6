# TP2-24 — Evidências recentes de métricas (CI, 28/11/2026)

**Origem verificável:** [GitHub Actions #46202793628](https://github.com/IgorMoraesTech/big-data-enade-grupo6/actions/runs/46202793628), job `docker-e2e`, conclusão **success**, artifact `docker-integration-evidence`. Os valores foram conferidos na saída do job; o artifact contém `benchmark-search.json`, `benchmark-no-cache.json` e `kafka-ingestion-lag.json`.

## Buscas HTTP (latência observada do cliente)

30 requisições **sequenciais** a uma API local no runner descartável para cada cenário.

| Indicador | Busca repetida (cache) | Consulta variável (sem hits) | Unidade |
|---|---:|---:|---|
| Sucessos | 30 | 30 | requisições |
| Falhas | 0 | 0 | requisições |
| p50 | 2,413 | 11,184 | ms |
| p95 | 3,325 | 14,358 | ms |
| p99 | 12,605 | 18,698 | ms |
| Hits Redis observados | 29 | 0 | requisições |
| Taxa de acerto cache | 96,67% | 0% | porcentagem |
| Vazão HTTP observada | 252,801 | 77,718 | respostas/s |

![Latência de buscas com e sem hits](figures/latencia_cache_ci_2026-11-28.svg)

**Interpretação:** o primeiro cenário repete o mesmo termo; o segundo acrescenta índices ao termo pesquisado (`cache_bust`). Logo, as consultas **não são idênticas** e a diferença não pode ser atribuída exclusivamente ao Redis. As 30 observações e o valor de p99 são insuficientes para conclusões robustas sobre desempenho em produção. `respostas/s` mede respostas HTTP, **não** documentos indexados por segundo.

## Kafka e recuperação de falha

O ensaio para o grupo de consumidores reiniciou o indexador após publicação de **80 documentos artificiais**, mediu o lag e verificou o número de documentos indexados:

| Indicador | Valor | Unidade |
|---|---:|---|
| Lag inicial | 0 | mensagens |
| Lag com indexador interrompido | 80 | mensagens |
| Lag após recuperação | 0 | mensagens |
| Documentos visíveis no Elasticsearch | 80/80 | documentos |
| Tempo de recuperação | 6,983 | segundos |
| Taxa observada de drenagem | 11,456 | docs/s |

![Evolução do lag Kafka sintético](figures/lag_kafka_ci_2026-11-28.svg)

A taxa `80/6,983 = 11,456 docs/s` **inclui reinício do container, polling e atualização do índice Elasticsearch**. Não é a vazão máxima sustentável do serviço nem a taxa de extração dos PDFs oficiais. Não extrapolar desempenho do laboratório de nó único para alta disponibilidade.

## Recuperação e limitação de cobertura

O mesmo workflow executou com sucesso os scripts de idempotência, reinício do indexador e dead-letter queue; entretanto, estes usam eventos sintéticos. A integração de busca publicou **duas questões transcritas** de 2023; não demonstra extração correta de 80 registros nem revisão manual das 50 questões exigidas na #23.

A infraestrutura é uma topologia de laboratório (Kafka: 1 broker KRaft; Elasticsearch: nó único e 0 réplicas; Redis: 1 instância). **Não há alta disponibilidade.** O Compose mantém Kafka PLAINTEXT por padrão e Kerberos não foi demonstrado, embora o suporte a configurações de cliente tenha sido preparado no PR #64.

## Reprodução

```bash
cp .env.example .env
docker compose up --build -d
python scripts/benchmark_search.py --query tecnologia --requests 30 --output evidence/benchmark-search.json
python scripts/benchmark_search.py --query tecnologia --requests 30 --cache-bust --output evidence/benchmark-no-cache.json
python scripts/benchmark_ingestion.py --count 80 --timeout 180 --output evidence/kafka-ingestion-lag.json
```

Os números acima pertencem **à execução indicada** e não devem ser reproduzidos como se fossem resultados idênticos em outra máquina. O procedimento de benchmark de ingestão interrompe/reinicia o indexador; só executar no laboratório.

**Estado da issue #24:** a medição inicial está documentada e gráficos/limitações registrados. Repetições estatísticas, dados ENADE reais, testes de carga concorrente e ambiente distribuído de múltiplos nós continuam pendentes e não podem ser declarados completos.
