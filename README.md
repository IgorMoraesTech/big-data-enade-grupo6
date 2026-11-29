# Big Data — Buscador de Questões ENADE (Grupo 6)

Projeto acadêmico de processamento e pesquisa de questões do ENADE. **Protótipo em desenvolvimento — não é a entrega final.**


## Comece aqui — entrega e gravação sem depender de ChatGPT (29/11/2026)

**Já é possível demonstrar o sistema em vídeo, sem esperar a avaliação manual de 50 questões do Álvaro (#23).** Isso **não** significa que a qualidade da extração, o Kerberos ou a conversão integral de mídias estejam concluídos. O vídeo **não foi comprovadamente gravado, publicado ou submetido** no repositório.

**Guia completo, autossuficiente:** **[Como preparar, gravar e publicar o vídeo sem ChatGPT](docs/GUIA_GRAVACAO_SEM_CHATGPT.md)**. Inclui sequência de tela com tempos para vídeo de até **5 minutos**, comandos reproduzíveis, testes, contas de laboratório, solução de erros e checklist da entrega.

**Outros documentos para seguir o trabalho sem a conversa:**
- [Roteiro cronometrado (resumido)](docs/ROTEIRO_VIDEO_TP2.md) — fala e sequência de telas.
- [Checklist de entrega e campos para links/recibo](docs/ENTREGA_TP2.md) — enviar GitHub + PDF SBC (máximo 12 páginas) + vídeo (máximo 5 minutos) até **29/11/2026 às 23h59**.
- [Como executar testes e validar recursos](docs/VALIDATION.md) — as ferramentas que já existem e o que cada teste comprova.
- [Arquitetura com limites reais](docs/ARCHITECTURE.md), [métricas reproduzíveis](docs/TP2-24-METRICS.md), [compilação e revisão do artigo](docs/ARTIGO_SBC_LEIA-ME.md), [mídias/RF04](docs/TP2-08-MIDIAS.md).
- [Issues do projeto](https://github.com/IgorMoraesTech/big-data-enade-grupo6/issues), [PRs](https://github.com/IgorMoraesTech/big-data-enade-grupo6/pulls) e [GitHub Actions](https://github.com/IgorMoraesTech/big-data-enade-grupo6/actions) — **sempre conferir atualizações**.

### Demonstração principal, do zero

Em Bash/WSL/Linux/macOS, na raiz do repositório (PowerShell: use `Copy-Item .env.example .env` em vez de `cp`):

```bash
git checkout main
git pull --ff-only origin main
cp .env.example .env
docker compose config --quiet
docker compose up --build -d
docker compose ps -a
curl -i http://127.0.0.1:8000/ready
docker compose run --rm api python -m scripts.produce sample/real_questions.jsonl
docker compose logs --tail=50 indexer
```

Somente depois de `/ready` indicar 200 e os registros ficarem pesquisáveis, abra **http://localhost:8000** (ou a prévia **privada** da porta 8000 em Codespaces). Pesquise **ética** para conferir as **duas questões transcritas associadas a provas ENADE 2023** (Enfermagem e Fisioterapia). Filtre por curso, repita a mesma busca para observar o indicador de cache, adicione uma questão à seleção e exporte PDF/JSON. Na interface, clique **Entrar**; autentique `estudante` / `demo123` e teste a estatística exclusiva do professor (**403**); saia e repita com `professor` / `demo123` (**200**). Credenciais **somente didáticas**. Não exponha a aplicação em rede pública.

Se desejar testar o caminho **fictício** de integração usado pelos smoketests, publique também `sample/example_question.json` via `docker compose run --rm api python -m scripts.produce sample/example_question.json`. O teste `scripts/smoke_ldap.py` usa o identificador dessa questão fictícia. Isso **não** integra a amostra real de ENADE nem a avaliação manual de 50 itens.

**Quando usar scripts de smoke no host:** requerem Python 3.12+, dependências de `requirements.txt`, Docker saudável e dados preparados acima:

```bash
python -m pip install -r requirements.txt
python -m pytest -q
python scripts/smoke_real_questions.py
python scripts/smoke_ldap.py
```

`smoke_real_questions.py` valida a busca das duas questões ENADE transcritas; `smoke_ldap.py` valida LDAP/403 e exportações com a amostra **fictícia**, por isso ambos têm pré-condições distintas. **Testes que passaram no CI não substituem verificar a apresentação em tela e o áudio do vídeo final.**

### Situação acadêmica sem maquiagem

| Bloco | Evidência atual | O que ainda falta |
| --- | --- | --- |
| Kafka, Elasticsearch, FastAPI, Redis, carrinho e exportação | Integração Docker E2E aprovada na PR #74; testes Python/Chromium aprovados | Não confundir laboratório de nó único com alta disponibilidade |
| Busca entre dois cursos | `sample/real_questions.jsonl` e `scripts/smoke_real_questions.py` | Duas transcrições não validam a extração de 50 questões |
| PDF ENADE 2023 | 8 documentos inventariados; 80 registros estruturados de Enfermagem/Fisioterapia | Acervo completo (#5), revisão humana das 50 questões (#23/Álvaro) |
| Mídia não textual, RF04 (#8) | PRs #73 e #74: auditoria de candidatos e portão estrutural de conversões; exemplo real de tabela de instruções | Revisar fidelidade de conversões em questões reais, fórmulas/diagramas |
| Segurança RF22 | LDAP 401/403/200 testado; parâmetros Kafka GSSAPI previstos | Kerberos **não** demonstrado entre serviços; Compose é inseguro para internet |
| Artigo SBC | `docs/artigo_sbc_tp2.tex` compila em 6 páginas na verificação anterior | Revisão do texto/resultados e referências, colaboração da Sharon (#59), PDF definitivo |
| Vídeo e submissão | Roteiro e guia operacional preparados | **Gravar, publicar, verificar acesso e submeter** por um integrante (#26/#27) |

**Evidências CI da última alteração de código:** [PR #74](https://github.com/IgorMoraesTech/big-data-enade-grupo6/pull/74), [Python/Chromium](https://github.com/IgorMoraesTech/big-data-enade-grupo6/actions/runs/46221365368), [Docker E2E](https://github.com/IgorMoraesTech/big-data-enade-grupo6/actions/runs/46221365370). Os resultados seguintes devem ser verificados na aba Actions. Outras métricas datadas estão em `docs/TP2-24-METRICS.md`; **não** extrapolar benchmarks sintéticos.

**Para continuar sem ChatGPT:** atualizar a `main`, consultar issues/PRs/Actions, ler os documentos acima, criar uma branch por mudança e não fechar uma issue sem evidências de seus critérios. Preservar a autoria do Álvaro (#23) e da Sharon (#59). A entrega final exige o recibo da plataforma; nenhum arquivo deste repositório comprova submissão por si só.

---


## Fluxo

PDF oficial → Python → JSON → Kafka → Elasticsearch → API FastAPI/Redis → Interface web.

O projeto inclui **login LDAP de laboratório** com estudantes e professores e proteção 403, mas **Kerberos SASL/GSSAPI ainda não está implementado**. As credenciais demonstrativas não são adequadas a produção.
A configuração local usa Kafka PLAINTEXT e Elasticsearch sem segurança, portanto
**não deve ser exposta à internet**.

Documentos:
- [Arquitetura e limitações](docs/ARCHITECTURE.md)
- [Contrato de dados](docs/SCHEMA.md)
- [Guia para colaborar](docs/TEAM.md)
- [Passos de validação](docs/VALIDATION.md)
- [Estrutura do relatório](docs/REPORT_OUTLINE.md)
- [Issues](https://github.com/IgorMoraesTech/big-data-enade-grupo6/issues)

## Pré-requisitos

Docker Engine + Compose v2, aproximadamente 4–6 GB de RAM livres para o
laboratório, e acesso à internet para obter imagens Docker e bibliotecas.
Para desenvolver fora do Docker: Python 3.12+.

## Iniciar a aplicação

```bash
cp .env.example .env
docker compose up --build -d
docker compose ps
curl http://localhost:8000/health
curl http://localhost:8000/ready
```

Windows PowerShell: `Copy-Item .env.example .env`.
O serviço `init-index` prepara mapping e analisador do Elasticsearch.
Aguarde a conclusão e confira seus logs: `docker compose logs init-index`.

- Web: http://localhost:8000
- Swagger: http://localhost:8000/docs
- Ver logs: `docker compose logs -f indexer`

## Exemplo fictício (teste do pipeline, NÃO é questão real do INEP)

```bash
docker compose run --rm api python -m scripts.produce sample/example_question.json
docker compose logs --tail=50 indexer
curl "http://localhost:8000/api/questions?q=etica"
curl "http://localhost:8000/api/questions?q=etica"
```

A primeira busca tende a mostrar `cache_hit:false` e a seguinte,
`cache_hit:true` se o Redis estiver disponível e o TTL não tiver expirado.

## Extração de prova real (etapa exploratória)

Coloque o PDF localmente e rode (no host, com dependências instaladas):

```bash
python -m scripts.extract_pdf --pdf prova.pdf --year 2023 --course "Sistemas de Informação" --area "Tecnologia" --section CE --source-url "URL_OFICIAL_DO_PDF" --output data/output/questoes.jsonl
```

O extrator é heurístico, depende da diagramação e **não resolve** OCR,
gabaritos ou fórmulas complexas. Revise manualmente todos os registros antes
de publicar com `python -m scripts.produce data/output/questoes.jsonl`.

## Login LDAP no ambiente de demonstração

O Compose inclui um servidor OpenLDAP interno (sem exposição da porta 389 na máquina).
Essas credenciais são **somente demonstrativas** e não devem ser reutilizadas:

- Estudante: `estudante` / `demo123`
- Professor: `professor` / `demo123`

**Login pela interface web:** abra `http://localhost:8000`. A tela inicial é a **busca pública**, sem exigir conta. Para autenticar, clique em **Entrar** no canto superior direito e informe as credenciais de demonstração. O formulário só aparece quando o botão é acionado. Após o login, o cabeçalho identifica o perfil e o botão vira **Minha conta**. Nesse painel há **Sair da conta** e o botão **Testar acesso a estatísticas do professor**, que chama a rota real `GET /api/professor/stats/courses`:
- com estudante, o backend retorna **HTTP 403**, mostrado na tela;
- com professor, retorna **HTTP 200** e a contagem de questões por curso;
- sem login, a rota protegida retorna **HTTP 401**.

Use **Sair da conta** para encerrar a sessão no servidor. A busca pública, o carrinho e as exportações não exigem autenticação nesta versão. O formulário não armazena senha nem token no armazenamento do navegador; a sessão usa cookie HttpOnly. **Este login é apenas para um laboratório privado**, sem TLS no serviço LDAP; não publicar Codespaces/serviços publicamente.

Pelo Swagger em `http://localhost:8000/docs`, use `POST /api/auth/login`
com `{"username":"estudante","password":"demo123"}` e, na mesma sessão
de navegador, acesse `GET /api/professor/stats/courses`: recebe **403**.
Sem login, recebe **401**. Login com `professor` permite consulta de
`GET /api/professor/questions/{question_id}/answer` e painel de cursos.
O navegador mantém a sessão em cookie HttpOnly por até uma hora.
`POST /api/auth/logout` encerra a sessão.

**Atenção:** o laboratório LDAP usa rede Compose sem TLS, apenas para
demonstração local; não o exponha à rede pública. Proteção Kerberos do
Kafka/Elasticsearch permanece pendente, assim como endurecimento
de segurança necessário para produção.

## Testes unitários

```bash
python -m pip install -r requirements.txt
python -m pytest -q
```

## Estado e escopo

A integração Docker ponta a ponta, a recuperação Kafka, o login OpenLDAP com
HTTP 403 e o cache Redis possuem testes automatizados no GitHub Actions.
O inventário restrito inclui **8 documentos de Enfermagem e Fisioterapia 2023**.
O extrator da issue #6 produziu **80 registros estruturados** (76 objetivas e
4 discursivas) nas duas provas; isso **não comprova 80 questões revisadas**
nem a avaliação manual de 50 questões exigida na issue #23.
A associação de gabaritos oficiais está implementada em etapa separada,
sem publicação de respostas na busca pública.

As medições de latência HTTP, cache, lag Kafka e drenagem de eventos
**sintéticos** estão documentadas com gráficos em
[TP2-24-METRICS.md](docs/TP2-24-METRICS.md). Não são evidência de vazão
máxima ou alta disponibilidade. A interface dispõe de suporte limitado a
Markdown, LaTeX/MathML e Mermaid; mídia complexa não foi validada integralmente.
Os clientes Kafka têm configuração opcional GSSAPI, **mas Kerberos operacional
entre serviços não foi implementado**.

O artigo SBC em `docs/artigo_sbc_tp2.tex` compila em **6 páginas A4**
no CI; falta revisar conteúdo final, contribuições e resultados das 50 questões.
O vídeo ainda **não foi gravado nem publicado**. Preparação do vídeo:
[ROTEIRO_VIDEO_TP2.md](docs/ROTEIRO_VIDEO_TP2.md).
Checklist e campos reais de entrega: [ENTREGA_TP2.md](docs/ENTREGA_TP2.md).
A revisão textual da Sharon (#59) e a validação do Álvaro (#23)
continuam independentes.

**Não afirmar** que RF01 (acervo integral), RF04 (conversão complexa),
RF22 (Kerberos) ou as metas de escala foram integralmente cumpridos.
Relatório e vídeo devem mostrar apenas comportamento observado, evidências e
limitações, sem inventar resultados.
