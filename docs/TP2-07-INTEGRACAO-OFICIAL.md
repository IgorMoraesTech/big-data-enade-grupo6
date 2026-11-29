# TP2-07 — Auditoria de integração com PDFs oficiais

Esta etapa não altera o extrator do Álvaro (#6), a revisão humana das 50 questões (#23) ou o acervo. Adiciona um verificador do fluxo **PDF local → extrator → gabarito definitivo**.

## Verificações

1. Abre as duas provas locais de Enfermagem e Fisioterapia 2023, registra SHA-256, tamanho e páginas físicas.
2. Executa o extrator original em modo estrito e exige 40 questões por curso: 38 objetivas com números 1–38 e 2 discursivas com números 1–2.
3. Rejeita identificadores duplicados, fonte incorreta e páginas que não existem no PDF local.
4. Associa as respostas por URL de prova/gabarito do manifesto, exigindo 76 letras objetivas e quatro discursivas sem alternativa ou anulação.
5. Escreve os resultados apenas quando essas verificações estruturais forem aprovadas.

Os resultados levam o status `auditoria_automatica_aprovada_sem_revisao_humana` e `questoes_revisadas_manualmente=0`. Isso **não comprova** que o texto, as tabelas e as imagens dos 80 enunciados são fiéis ao PDF. A questão #23 exige separadamente 50 revisões humanas.

## Executar localmente

Com dependências Python e as duas provas já disponíveis em data/raw (arquivos fora do Git):

```bash
python -m scripts.verify_official_pipeline --manifest data/manifest.csv --raw-dir data/raw --keys data/gabaritos_definitivos_2023.csv --output data/output/questoes_com_gabarito.jsonl --report data/output/auditoria_integracao_2023.json
```

Se o PDF estiver ausente, a execução falha: não simula uma prova nem afirma sucesso.

## Execução manual no GitHub

Abrir **Actions → Auditar pipeline oficial ENADE 2023 (manual) → Run workflow**. O workflow baixa as duas provas do repositório institucional RIEP pelos URLs do manifesto, executa o extrator e produz um artifact com **apenas** o relatório quando a auditoria passar. Bloqueios do servidor externo geram falha explícita.

**Proveniência:** o workflow usa as URLs HTTPS RIEP do manifesto. O downloader registra os hashes dos bytes retornados via HTTP e o auditor registra os hashes dos PDFs processados. O campo `origem_http_verificada_nesta_execucao=false` é uma ressalva do **auditor isolado**, que não atesta o download por si só; combinar relatório e logs do passo de download para identificar a origem da execução. O hash não é autenticação criptográfica da instituição.

## Testes de regressão

```bash
python -m pytest -q tests/test_verify_official_pipeline.py
python -m pytest -q
```

Os testes usam **PDFs e enunciados fictícios**. Cobrem contagens, números, fontes, páginas, letras, duplicatas e falhas seguras. **Não são a validação oficial**.

## Fechamento da issue

Fechar #7 somente depois de executar o fluxo com PDFs efetivamente oficiais, conferir o relatório de integridade e realizar inspeção de amostras de questão↔página↔gabarito. A revisão de 50 questões permanece com o Álvaro (#23), sem interferência desta alteração.

## Evidência de execução real — 29/11/2026

- [GitHub Actions #46219440817](https://github.com/IgorMoraesTech/big-data-enade-grupo6/actions/runs/46219440817), branch temporária de CI, conclusão **success**, artefato `auditoria-integracao-oficial-2023` (ID 15292294482, expira em 06/12/2026). A execução usou **PDFs efetivamente baixados das URLs RIEP do manifesto**, não PDFs de teste.
- **Enfermagem**: `2023_PV_enfermagem.pdf`, 9.117.323 bytes, SHA-256 `41d267263ed395bda17ac07543fe54cb2a76dfbbdb3777f0da3d1a057176d0cc`.
- **Fisioterapia**: `2023_PV_fisioterapia.pdf`, 8.932.646 bytes, SHA-256 `de34c0f531379814a7bb771041d430327756962af152cd71bf7336dffd3f3ec4`.
- Ambos os hashes correspondem aos registros de `evidence/download_catalog.csv` previamente catalogados. O workflow conferiu **80 questões estruturadas**, **76 objetivas com gabarito**, **4 discursivas sem alternativa**, **0 anulações** e **0 revisões humanas**.
- A tentativa anterior [run #46219392020](https://github.com/IgorMoraesTech/big-data-enade-grupo6/actions/runs/46219392020) usando o host `download.inep.gov.br` falhou por **ConnectionResetError** antes da extração; a execução RIEP sucedeu. Isso não deve ser omitido como se ambas as fontes tivessem sido acessíveis.

**Limites:** a confirmação de contagem, fonte, páginas dentro do arquivo e letra correspondente ao gabarito **não mede acerto textual ou visual de cada extração**. Não afirmar 50 questões revisadas; essa validação humana continua na #23. O requisito de testes com exemplos reais conferidos manualmente da issue #7 permanece pendente até documentar a conferência visual das respostas em amostra representativa.
