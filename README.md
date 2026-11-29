# Big Data — Buscador de Questões ENADE (Grupo 6)

Projeto acadêmico de processamento e pesquisa de questões do ENADE. **Protótipo funcional de laboratório**, com limitações de acervo histórico, mídia complexa e segurança Kerberos explicitadas nas evidências.


## Fluxo

PDF oficial → Python → JSON → Kafka → Elasticsearch → API FastAPI/Redis → Interface web.

O projeto inclui **login LDAP de laboratório** com estudantes e professores e proteção 403. Um **laboratório separado de Kafka e MIT Kerberos** demonstrou autenticação real SASL/GSSAPI, mas o pipeline principal e Elasticsearch continuam **sem Kerberos** (RF22 incompleto). As credenciais demonstrativas não são adequadas a produção.
A configuração local usa Kafka PLAINTEXT e Elasticsearch sem segurança, portanto
**não deve ser exposta à internet**.

Documentos:
- [Arquitetura e limitações](docs/ARCHITECTURE.md)
- [Contrato de dados](docs/SCHEMA.md)
- [Guia para colaborar](docs/TEAM.md)
- [Experimento Kerberos isolado e limitações](docs/TP2-21-KERBEROS.md)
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

## Teste de integração com questões transcritas do ENADE 2023

O arquivo `sample/real_questions.jsonl` contém **duas questões transcritas** e vinculadas a PDFs oficiais (Enfermagem e Fisioterapia, 2023). Depois de subir o Compose, publique as duas via Kafka:

```bash
docker compose run --rm api python -m scripts.produce sample/real_questions.jsonl
docker compose logs --tail=50 indexer
curl 'http://localhost:8000/api/questions?q=%C3%A9tica&page_size=100'
```

O envio confirmado pelo produtor **não garante indexação imediata**; aguarde o consumidor processar os eventos. A consulta por `ética` deve recuperar os registros dos dois cursos. O teste de integração específico compara IDs, cursos, ano, URLs e páginas armazenadas, e verifica que a busca pública não retorna `answer`:

```bash
python -m pip install -r requirements.txt
python scripts/smoke_real_questions.py
```

Este script usa a API em `127.0.0.1:8000` e requer Docker ativo e as duas questões já publicadas. A presença de duas questões transcritas **não comprova a precisão de 80 extrações** nem substitui a revisão manual de 50 questões (#23). O teste `scripts/smoke_ldap.py` usa ainda o registro **fictício** de `sample/example_question.json` e só deve ser executado após publicar esse exemplo.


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

## Transcrição manual de um gráfico oficial (RF04, exemplo limitado)

A questão 03 de Enfermagem 2023 tem um gráfico de vacinação com sete imunizantes
em cinco anos. Uma tabela Markdown foi transcrita e conferida visualmente na
[página 5 da prova oficial](https://riep.inep.gov.br/bitstreams/c54c9655-3ffe-4b4d-a5cc-dc02785b7af5/download#page=5).
A versão opcional de pós-processamento só aplica a tabela ao `context` da questão
quando o PDF de origem possui o hash esperado. O frontend renderiza tabelas Markdown
existentes no `context`; outras imagens e gráficos permanecem sem conversão.
Veja os comandos e as ressalvas em [TP2-08-MIDIAS.md](docs/TP2-08-MIDIAS.md).

## Estado e escopo

A integração Docker ponta a ponta, a recuperação Kafka, o login OpenLDAP com
HTTP 403 e o cache Redis possuem testes automatizados no GitHub Actions.
O inventário restrito inclui **8 documentos de Enfermagem e Fisioterapia 2023**.
O extrator da issue #6 produziu **80 registros estruturados** (76 objetivas e
4 discursivas) nas duas provas; isso **não comprova 80 questões revisadas**.
A issue #23 foi concluída com uma **amostra de 50 questões objetivas revisadas**
(25 por curso), das quais **44/50 (88%)** foram marcadas integralmente corretas
segundo a conferência humana documentada na [validação](docs/VALIDACAO_50.md).
A amostra não valida discursivas, imagens, gabaritos nem outras edições.
A associação de gabaritos oficiais está implementada em etapa separada,
sem publicação de respostas na busca pública.

As medições de latência HTTP, cache, lag Kafka e drenagem de eventos
**sintéticos** estão documentadas com gráficos em
[TP2-24-METRICS.md](docs/TP2-24-METRICS.md). Não são evidência de vazão
máxima ou alta disponibilidade. A interface dispõe de suporte limitado a
Markdown, LaTeX/MathML e Mermaid; mídia complexa não foi validada integralmente.
Os clientes Kafka têm configuração opcional GSSAPI, **mas Kerberos operacional
entre serviços não foi implementado**.

O artigo SBC em `docs/artigo_sbc_tp2.tex` compila em **7 páginas A4**
com dados acadêmicos e a auditoria de 50 questões incorporados. A revisão editorial
da Sharon (#59) permanece independente e pendente; o envio final dos entregáveis
deve ser confirmado na plataforma da disciplina.
Checklist e campos reais de entrega: [ENTREGA_TP2.md](docs/ENTREGA_TP2.md).

**Não afirmar** que RF01 (acervo integral), RF04 (conversão complexa),
RF22 (Kerberos) ou as metas de escala foram integralmente cumpridos.
Relatório e vídeo devem mostrar apenas comportamento observado, evidências e
limitações, sem inventar resultados.
