# Guia independente de gravação — TP2 ENADE (Grupo 6)

> **Situação em 29/11/2026:** o repositório já permite demonstrar o pipeline, busca interdisciplinar com **duas questões transcritas de fontes ENADE 2023**, cache, carrinho/exportação e controle de acesso LDAP (401/403/200). A gravação e a publicação do vídeo **não** estão comprovadas neste registro. A auditoria manual de 50 questões (#23, Álvaro) não é pré-requisito operacional para gravar essas funções, mas **é exigida pelo professor para avaliar a qualidade da extração**; não a apresente como realizada.
>
> **Prazo acadêmico:** 29/11/2026, 23h59 (horário local da disciplina). Duração máxima do vídeo: **5 minutos**. Repositório, PDF SBC e vídeo são entregáveis distintos.

Este arquivo foi escrito para permitir **gravar o vídeo sem precisar de conversa com ChatGPT**. O README é a porta de entrada; aqui estão os passos detalhados. Leia também [roteiro cronometrado](ROTEIRO_VIDEO_TP2.md), [entrega](ENTREGA_TP2.md) e [validação](VALIDATION.md).

## 1. O que mostrar e o que não afirmar

| Demonstração possível | Evidência / origem | Limite |
| --- | --- | --- |
| Pipeline estruturado JSON → Kafka → consumidor → Elasticsearch → FastAPI | `.github/workflows/docker-e2e.yml` e `scripts/smoke_e2e.py` | Não é demonstração de extração automática de todos os PDFs |
| Busca `ética` retornando Enfermagem e Fisioterapia | `sample/real_questions.jsonl`, `scripts/smoke_real_questions.py` | Duas questões transcritas com referência ENADE, **não** 50 revisadas |
| Filtros, paginação, fonte PDF/página, destaques | Interface `frontend/index.html`; testes Chromium e Docker | Conferir o que de fato aparece no navegador ao gravar |
| Busca repetida com indicação de cache | Texto `Consulta sem cache` / `Resposta do cache Redis`; Redis no Compose | O cache pode já estar aquecido; não fabricar diferença ou latência |
| Seleção e exportação PDF/JSON | Botões de `frontend/index.html`, carrinho Redis | Exportação pública não divulga gabaritos |
| Login estudante → HTTP 403; professor → HTTP 200 | OpenLDAP de laboratório; `scripts/smoke_ldap.py` | **LDAP não é Kerberos**. Ambiente **não** é seguro para produção |
| Métricas de busca e lag | [medições históricas verificadas](TP2-24-METRICS.md) e execução Actions correspondente | Medições sintéticas/controladas; não afirmar throughput máximo nem HA |
| PDFs e mídia visual | [documentação RF04](TP2-08-MIDIAS.md) | Conversões complexas ainda incompletas; não chamar 113 candidatos de 113 conversões |

**Não é necessário aguardar a PR do Álvaro para gravar a demonstração acima.** É necessário incorporar à versão final **somente** resultados que a equipe efetivamente validou; não declarar taxa de extração manual se a issue #23 continuar sem revisão completa. A revisão textual da Sharon (#59) é independente.

## 2. Preparar o computador ou Codespaces

**Requisitos:** Git, Docker Engine com `docker compose` v2, aproximadamente 4–6 GB RAM livres, internet para baixar imagens e, para testes Python executados no host, Python 3.12+ e dependências do `requirements.txt`. Em Codespaces, manter a porta 8000 **Private**; não publicar o Elasticsearch nem a porta 9200.

Na pasta do projeto, em terminal Bash/WSL/Linux/macOS:

```bash
git checkout main
git pull --ff-only origin main
cp .env.example .env
docker compose config --quiet
docker compose up --build -d
docker compose ps -a
curl -i http://127.0.0.1:8000/health
curl -i http://127.0.0.1:8000/ready
```

No **PowerShell**, substitua somente a cópia do ambiente por `Copy-Item .env.example .env`. Se `curl` não funcionar como indicado, abra `http://localhost:8000/health` e `http://localhost:8000/ready` no navegador. Após a inicialização, `ready` deve retornar 200 com `status: ready`; **503 significa que ainda há falha/dependência indisponível**, não que o pipeline está pronto. Para diagnosticar:

```bash
docker compose logs --tail=100 init-index api indexer kafka elasticsearch redis ldap
docker compose ps -a
```

`init-index` é um job de inicialização que normalmente termina com sucesso; não precisa permanecer rodando como serviço. Não use `docker compose down -v` se desejar **preservar** dados locais: o `-v` apaga os volumes persistentes do laboratório.

## 3. Publicar dados para a demonstração

O workflow Docker E2E executa estes mesmos caminhos. Para preparar a busca entre cursos, faça:

```bash
docker compose run --rm api python -m scripts.produce sample/real_questions.jsonl
docker compose logs --tail=50 indexer
```

O produtor confirma envio ao Kafka; **não confunda confirmação de envio com indexação já concluída**. Aguarde a busca retornar os dois exemplos, usando o navegador ou:

```bash
curl 'http://127.0.0.1:8000/api/questions?q=%C3%A9tica&page_size=100'
```

Os resultados esperados no teste são os dois IDs do arquivo `sample/real_questions.jsonl` (Enfermagem e Fisioterapia, 2023). Não presuma que são apenas duas questões no índice se houver dados anteriores.

**Opcional: teste de integração com questão fictícia** — execute se quiser demonstrar/validar a API e o teste LDAP via script com o ID específico `sample-didatico-01`:

```bash
docker compose run --rm api python -m scripts.produce sample/example_question.json
```

A questão em `sample/example_question.json` é **fictícia** e não deve ser atribuída ao INEP. O script `scripts/smoke_ldap.py` depende desse registro para alguns testes de carrinho e exportação.

## 4. Sequência de gravação em tela (alvo: 4min40s, margem de 20s)

| Tempo alvo | Na tela | Fala curta, sem inventar resultados |
| --- | --- | --- |
| 0:00–0:30 | GitHub/README + arquitetura em `docs/ARCHITECTURE.md` | “O Grupo 6 desenvolveu um protótipo de busca de questões ENADE: dados estruturados são publicados no Kafka, indexados no Elasticsearch e consultados pela API FastAPI. Redis apoia cache e seleção.” |
| 0:30–1:05 | Terminal: `docker compose ps`, produtor, logs indexer | “Nesta execução, o produtor confirma as mensagens; o consumidor indexa pelo identificador da questão. Os dois registros de exemplo são transcrições vinculadas a fontes ENADE 2023.” |
| 1:05–1:55 | Navegador: `http://localhost:8000`, buscar **ética**, mostrar os dois cursos, filtrar um curso e voltar | “A busca recupera questões de Enfermagem e Fisioterapia; o resultado informa ano, curso e PDF/páginas de origem.” |
| 1:55–2:35 | Repetir a **mesma** busca para mostrar cache; clicar `Adicionar à seleção` e `Exportar PDF`/`Exportar JSON` | “A interface indica cache nas buscas repetidas. O carrinho mantém questões na sessão e exporta sem revelar gabaritos na rota pública.” |
| 2:35–3:25 | `Entrar`; `estudante`/`demo123`, `Testar acesso a estatísticas do professor` → **403**; sair; `professor`/`demo123` → **200** | “O OpenLDAP de laboratório autentica dois perfis. O backend recusa a consulta restrita para estudante e permite para professor.” |
| 3:25–4:10 | Abrir [Actions Docker E2E](https://github.com/IgorMoraesTech/big-data-enade-grupo6/actions/workflows/docker-e2e.yml) e [métricas](TP2-24-METRICS.md) | “Testamos idempotência, recuperação de eventos e fila de erros com dados fictícios, além de latência e lag em execução controlada. Esses valores não são medições em produção.” |
| 4:10–4:40 | `README.md`, status/limitações, link do relatório | “O inventário atual é limitado a Enfermagem e Fisioterapia 2023. A validação manual das 50 questões, conversão de mídia complexa e Kerberos completo ainda exigem comprovação.” |

**Esta é uma proposta de fala**, não prova de que os passos foram gravados. Se alguma função falhar, grave novamente após corrigir ou **declare a falha**, em vez de editar uma simulação para parecer funcional. Reserve tempo para a conclusão; o teto formal é **5:00**, não 5:01.

### Login demonstrativo (somente laboratório)

- Estudante: usuário `estudante`; senha `demo123`.
- Professor: usuário `professor`; senha `demo123`.
- No topo da página, clicar **Entrar**. O painel de perfil usa **Minha conta** após login. A ação **Testar acesso a estatísticas do professor** mostra **HTTP 403** para o estudante e **HTTP 200** para o professor.
- Usar **Sair da conta** entre os dois logins. Visitante sem login recebe **401** na rota protegida.

Nunca mostrar `.env`, tokens, senhas reais, chaves, dados privados ou credenciais administrativas na gravação. Essas credenciais são **públicas e apenas didáticas**.

## 5. Checagens antes de abrir o gravador

- [ ] `docker compose ps` mostra serviços necessários ativos e dependências saudáveis.
- [ ] `/ready` retorna 200.
- [ ] Questões de **dois cursos** aparecem para `ética`; não confundir com a questão fictícia.
- [ ] Busca repetida indica `Resposta do cache Redis` (se não mostrar, investigar, não afirmar).
- [ ] Carrinho adiciona ao menos uma questão e exportações PDF/JSON abrem.
- [ ] Login estudante reproduz 403; professor, 200; sair da conta funciona.
- [ ] Browser não exibe segredos; se estiver em Codespaces, porta 8000 é **privada**.
- [ ] Fontes e medidas foram conferidas nos links atuais de Actions.
- [ ] Roteiro foi ensaiado com cronômetro em **até cinco minutos**.
- [ ] A gravação será feita **com tela e áudio reais** e legíveis.

## 6. Falhas comuns e soluções que não mascaram o problema

| Problema | Diagnóstico / ação |
| --- | --- |
| `ready` retorna 503 | Inspecionar `docker compose ps -a` e logs de `init-index`, `api`, `elasticsearch` e `redis`; aguardar dependências; não gravar pronto antes de 200 |
| Nenhuma questão em `ética` | Conferir execução do produtor, logs do `indexer`, se `sample/real_questions.jsonl` foi enviado e se o índice inicializou; checar filtros e termo de busca |
| Busca mostra cache antes do primeiro clique | TTL é 60 s por padrão (`.env.example`), pode existir consulta anterior; usar termo/filtro diferente ou explicar cache já aquecido — **não** apagar volumes só para fabricar vídeo |
| Seleção/exportação falha | Verificar sessão/cookie, rede, Redis e respostas HTTP; consultar logs da API |
| Login falha | Confirmar LDAP saudável, credenciais didáticas, logout e que a porta foi mantida privada |
| 403 não aparece | Garantir que está autenticado como **estudante**, não professor; clicar no botão próprio; conferir rede/estado da sessão |
| Docker não sobe / falta memória | Fechar aplicativos pesados, conferir recursos e `docker compose logs`. Não mudar o Compose de modo inseguro para “fazer passar” |
| Teste `smoke_ldap.py` falha por falta da questão exemplo | Publicar `sample/example_question.json` **fictício** antes desse teste; ele usa o ID específico da amostra |
| Código ou tela diferente deste guia | Conferir `git status`, `git log -1 --oneline`, PRs recentes, `docs/ROTEIRO_VIDEO_TP2.md` e comandos da branch **main** |

Testes adicionais no computador com Python e dependências instaladas (não são substitutos para a gravação):

```bash
python -m pip install -r requirements.txt
python -m pytest -q
python scripts/smoke_real_questions.py
python scripts/smoke_ldap.py
```

Os dois últimos exigem o Docker ativo; `smoke_real_questions.py` exige as duas questões publicadas; `smoke_ldap.py` exige também o exemplo fictício. Se for usar Windows sem Python instalado, pode usar as evidências do GitHub Actions, sem afirmar que executou localmente.

## 7. Depois de gravar: entrega e independência da conversa

1. Verificar a duração **≤ 5:00**, legibilidade dos textos, áudio, cenas de acesso 403/200 e que nenhum segredo aparece.
2. Publicar no serviço de vídeo aceito pela disciplina; abrir o link numa **janela anônima** (ou dispositivo sem a conta) para verificar permissão.
3. Confirmar a versão final do **PDF SBC** compilado e revisado visualmente (máximo 12 páginas); o código LaTeX isolado não equivale ao PDF enviado.
4. Conferir o GitHub com acesso de leitor, o repositório e os arquivos de configuração; não versionar segredos.
5. Registrar **links reais** e evidência de submissão em [docs/ENTREGA_TP2.md](ENTREGA_TP2.md) e nas issues #26 e #27. Não marcar entrega confirmada antes do recibo da plataforma.

O enunciado diz que **um integrante** deve realizar a submissão por todo o grupo. A necessidade de alguém fazer a gravação, publicar o vídeo e submeter a atividade **não depende da disponibilidade de ChatGPT**. Não fechar #23 (Álvaro) ou #59 (Sharon) sem suas contribuições e sem evidências.

## 8. Para retomar desenvolvimento sem ChatGPT Plus

1. Abrir [repositório](https://github.com/IgorMoraesTech/big-data-enade-grupo6), consultar os commits mais recentes da `main`, [issues abertas](https://github.com/IgorMoraesTech/big-data-enade-grupo6/issues) e [PRs](https://github.com/IgorMoraesTech/big-data-enade-grupo6/pulls).
2. Ler [README](../README.md), [arquitetura](ARCHITECTURE.md), [validação](VALIDATION.md), [RF04](TP2-08-MIDIAS.md), [métricas](TP2-24-METRICS.md), [artigo](ARTIGO_SBC_LEIA-ME.md) e [entrega](ENTREGA_TP2.md).
3. Antes de mudar código, criar branch a partir da `main`, escrever/testar a implementação, abrir PR, aguardar checks relevantes e integrar só com evidências.
4. Manter #5/#23 no escopo do Álvaro e #59 no escopo da Sharon, sem substituí-los silenciosamente.
5. Priorizar o que o professor exige: o vídeo já pode demonstrar o funcionamento disponível, mas o RF22 Kerberos, RF04 multimídia e RNF03 de 50 questões **não** devem ser declarados atendidos se continuarem incompletos.

**Este guia é documentação de reprodução e roteiro; não constitui prova de gravação, testes locais nesta máquina ou submissão.**
