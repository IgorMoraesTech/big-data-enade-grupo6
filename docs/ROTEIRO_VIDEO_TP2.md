# TP2-26 — roteiro de vídeo demonstrativo (até 5 minutos)

**Não gravado/publicado.** As duas questões transcritas de Enfermagem e Fisioterapia 2023 já estão versionadas em sample/real_questions.jsonl e foram indexadas no Docker E2E. Adapte o roteiro se algum passo não funcionar. Os resultados mostrados devem ser da execução real, não imagens simuladas. Deixe o Codespaces com porta 8000 **Private**; não publicar a porta 9200 do Elasticsearch.

| Intervalo alvo | Tela e demonstração | Fala sugerida |
|---|---|---|
| 0:00–0:30 | GitHub, README, arquitetura (docs/ARCHITECTURE.md) e Compose | “Criamos um pipeline de questões do ENADE que recebe dados estruturados no Kafka, indexa no Elasticsearch e oferece busca pela interface web. O Redis faz cache e guarda a seleção de questões.” |
| 0:30–1:05 | Terminal: `docker compose ps`; produtor `docker compose run --rm api python -m scripts.produce sample/real_questions.jsonl` com a main atualizada; `docker compose logs --tail=30 indexer` | “As questões passam por validação do esquema, são publicadas no Kafka e o consumidor registra cada uma no Elasticsearch.” |
| 1:05–1:55 | Site na porta 8000. Pesquisar **ética**, que foi verificado para as duas questões transcritas;  mostrar curso, ano, PDF e páginas; aplicar filtros | “As questões estão associadas à prova e página de origem. É possível pesquisar e filtrar por curso e ano.” |
| 1:55–2:35 | Repetir busca idêntica e mostrar indicação de cache Redis; selecionar questão e exportar PDF/JSON | “A busca repetida pode ser respondida pelo cache. A seleção por sessão é mantida no Redis e exportada nos dois formatos.” |
| 2:35–3:25 | Na interface, clicar em **Entrar**: login do estudante `estudante`/`demo123`, **Testar acesso a estatísticas do professor** → HTTP 403; sair, login `professor`/`demo123` → 200 | “O login é realizado por OpenLDAP no backend. Um estudante autenticado recebe HTTP 403 ao tentar acessar recurso reservado ao professor.” |
| 3:25–4:10 | GitHub Actions [#46202793628](https://github.com/IgorMoraesTech/big-data-enade-grupo6/actions/runs/46202793628), docs/TP2-24-METRICS.md (p50/p95/p99, lag 80→0, 80 registros **sintéticos**) | “Executamos testes automatizados de recuperação e medimos a latência HTTP em um ambiente temporário. Esses valores vêm de uma questão fictícia, não de um acervo em escala.” |
| 4:10–4:40 | README/relatório: limitações | “A extração de duas provas gerou 80 registros estruturados, mas a validação humana de 50 questões ainda está pendente. Mídia complexa e Kerberos real não foram concluídos. O projeto é um protótipo acadêmico.” |

**Antes de gravar:** ensaiar sem ultrapassar 5 minutos; confirmar link acessível, áudio, resolução e credenciais somente demonstrativas. **Não inventar resultados e não mostrar uma busca interdisciplinar que não retorne questões reais de dois cursos.** Se a integração real falhar, apresentar a limitação e a evidência do pipeline fictício com transparência.

**Preparação operacional:** com `main` atualizada, executar `git pull origin main`, `cp .env.example .env`, `docker compose up --build -d`, `docker compose run --rm api python -m scripts.produce sample/real_questions.jsonl`, e verificar `python scripts/smoke_real_questions.py` e `python scripts/smoke_ldap.py` se as dependências Python estiverem instaladas. No PowerShell usar `Copy-Item .env.example .env`. Não expor publicamente portas 8000/9200, segredos ou `.env`. As duas questões demonstradas não são a amostra das 50 revisões da #23.

**Publicação necessária:** gravar vídeo real com áudio, confirmar duração **≤5:00**, publicar link no serviço aceito pelo professor, testar em janela anônima e registrar o link verdadeiro na issue #26 e em `docs/ENTREGA_TP2.md`. O roteiro não comprova gravação.
