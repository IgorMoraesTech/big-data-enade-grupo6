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

Abrir **Actions → Auditar pipeline oficial ENADE 2023 (manual) → Run workflow**. O workflow baixa as duas provas oficiais pelo domínio INEP, executa o extrator e produz um artifact com **apenas** o relatório quando a auditoria passar. Bloqueio de acesso ao INEP gera falha explícita e não significa teste positivo.

**Proveniência:** os URLs de download no workflow são do domínio INEP e os URLs do manifesto são bitstreams RIEP; não deduzir igualdade dos arquivos por terem o mesmo nome. O relatório informa hash SHA-256 do arquivo realmente processado e `origem_http_verificada_nesta_execucao=false`, pois o teste estrutural não atesta a origem HTTP por si só. Conferir equivalência com a fonte RIEP quando acessível.

## Testes de regressão

```bash
python -m pytest -q tests/test_verify_official_pipeline.py
python -m pytest -q
```

Os testes usam **PDFs e enunciados fictícios**. Cobrem contagens, números, fontes, páginas, letras, duplicatas e falhas seguras. **Não são a validação oficial**.

## Fechamento da issue

Fechar #7 somente depois de executar o fluxo com PDFs efetivamente oficiais, conferir o relatório de integridade e realizar inspeção de amostras de questão↔página↔gabarito. A revisão de 50 questões permanece com o Álvaro (#23), sem interferência desta alteração.
