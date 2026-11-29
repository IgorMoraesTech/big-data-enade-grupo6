# Avaliação da qualidade da extração: 50 questões ENADE 2023

## 1. Objetivo e escopo

Esta avaliação mede a qualidade da extração de questões objetivas de duas provas oficiais do ENADE 2023, confrontando os registros JSONL produzidos pelo extrator com as páginas dos PDFs originais.

A amostra contém 50 questões: 25 de Enfermagem e 25 de Fisioterapia. A seleção é sistemática, distribuída ao longo da prova, e não aleatória. Portanto, os resultados descrevem somente esta amostra e não devem ser generalizados para todos os cursos, edições ou tipos de questão do ENADE.

Foram avaliados seis campos: número da questão, seção, tipo, enunciado, alternativas e páginas de origem. A revisão foi realizada manualmente por um revisor, em cinco blocos de dez questões, com duração aproximada de 1h40min. Não houve questão declarada como impossível de avaliar.

## 2. Fontes e rastreabilidade

Foram utilizadas as seguintes provas oficiais:

| Curso | PDF oficial | Tamanho | Páginas | SHA-256 |
|---|---|---:|---:|---|
| Enfermagem | [2023_PV_enfermagem.pdf](https://download.inep.gov.br/enade/provas_e_gabaritos/2023_PV_enfermagem.pdf) | 9.117.323 bytes | 40 | `41d267263ed395bda17ac07543fe54cb2a76dfbbdb3777f0da3d1a057176d0cc` |
| Fisioterapia | [2023_PV_fisioterapia.pdf](https://download.inep.gov.br/enade/provas_e_gabaritos/2023_PV_fisioterapia.pdf) | 8.932.646 bytes | 40 | `de34c0f531379814a7bb771041d430327756962af152cd71bf7336dffd3f3ec4` |

As extrações comparadas foram `data/output/2023_enfermagem.jsonl` e `data/output/2023_fisioterapia.jsonl`. Cada arquivo contém 40 registros: 38 objetivos e 2 discursivos. A amostra auditada, entretanto, contém somente questões objetivas, conforme o plano de validação.

Os arquivos `evidence/validation_50_source_report.json` e `evidence/validation_50_reviewed.csv` preservam, respectivamente, os dados de integridade das fontes e os registros da conferência humana. O relatório de fontes é produzido na etapa de preparação automática e mantém `human_reviews_completed=0` por projeto; ele não é a contagem da auditoria concluída. A contagem final de revisões está no resultado gerado pelo comando de validação.

## 3. Procedimento de avaliação

Para cada uma das 50 questões, o revisor localizou o item no PDF oficial e confrontou-o com o registro correspondente no JSONL. Foram conferidos:

1. **Número:** associação ao número correto da questão.
2. **Seção:** classificação em Formação Geral (FG) ou Componente Específico (CE).
3. **Tipo:** classificação como questão objetiva.
4. **Enunciado:** integridade do texto, ordem, contexto e associação à questão.
5. **Alternativas:** presença, integridade e associação das alternativas A–E.
6. **Páginas:** correspondência entre as páginas físicas registradas e aquelas em que a questão aparece no PDF.

Cada campo recebeu `certo` ou `errado`. Divergências foram descritas na coluna de observações e categorizadas. As páginas candidatas geradas automaticamente não foram tratadas como confirmação: a página física foi conferida durante a revisão.

A conferência foi feita em cinco blocos de dez questões. O tempo total informado foi de aproximadamente 1h40min. O revisor informou não ter encontrado questão impossível de avaliar.

## 4. Resultados

O script `scripts/validation_50.py` foi executado sobre a planilha preenchida e gerou `evidence/validation_50_results.json`. O resultado registra 50 revisões, distribuídas igualmente entre os dois cursos.

| Campo | Acertos | Total | Taxa |
|---|---:|---:|---:|
| Número | 50 | 50 | 100% |
| Seção | 50 | 50 | 100% |
| Tipo | 50 | 50 | 100% |
| Enunciado | 48 | 50 | 96% |
| Alternativas | 44 | 50 | 88% |
| Páginas | 50 | 50 | 100% |
| Registro integral (seis campos simultaneamente corretos) | 44 | 50 | 88% |

A taxa por campo corresponde ao número de registros marcados como corretos naquele campo dividido por 50. A taxa de registro integral considera correta somente a questão cujos seis campos foram avaliados como corretos.

Os resultados indicam desempenho elevado na identificação do número, seção, tipo e páginas dentro desta amostra. As principais divergências observadas concentraram-se nas alternativas e, em menor quantidade, no enunciado.

## 5. Erros observados

Foram identificadas seis questões com pelo menos um campo incorreto:

- **Enfermagem, questão 01:** o conector “PORQUE” e uma legenda de imagem não foram mantidos no enunciado e apareceram no final da alternativa E. As alternativas A–D foram consideradas corretas.
- **Fisioterapia, questão 01:** apresentou a mesma ocorrência observada na questão 01 de Enfermagem. Também foi anotada uma colisão de numeração com o registro discursivo D1, que recebeu `number=1`; essa colisão está fora dos seis campos medidos.
- **Enfermagem, questão 03:** texto e rótulos associados ao gráfico de vacinação foram incorporados à alternativa E. As alternativas A–D foram consideradas corretas.
- **Fisioterapia, questão 03:** ocorrência equivalente envolvendo rótulos, nomes e valores do gráfico de vacinação incorporados à alternativa E.
- **Enfermagem, questão 35:** rótulos e valores do gráfico de IMC foram incorporados à alternativa E.
- **Fisioterapia, questão 27:** rótulos e unidades de um gráfico foram incorporados à alternativa E.

Em duas questões (01 de cada curso), o enunciado foi marcado como incorreto. Nas seis questões acima, as alternativas foram marcadas como incorretas. Os detalhes e as descrições completas estão na planilha de revisão.

O padrão observado sugere uma limitação na separação entre texto corrido e conteúdo textual de elementos gráficos: rótulos, legendas, eixos e valores podem ser lidos em uma ordem inadequada e associados ao texto de uma alternativa. Também foram observadas quebras ocasionais de palavras no texto extraído, registradas nas observações da planilha; elas não foram consideradas erro nos campos avaliados quando não prejudicaram a correspondência do conteúdo.

## 6. Limitações e ameaças à validade

- A amostra contém 50 questões objetivas de apenas dois cursos e uma edição (2023), selecionadas sistematicamente e não aleatoriamente. Não representa todo o acervo do ENADE.
- O protocolo não avalia questões discursivas, gabaritos, imagens, diagramas, tabelas ou a fidelidade semântica de conteúdo gráfico.
- A leitura humana do JSONL é menos direta do que a leitura do PDF: a estrutura serializada, as quebras de linha e a apresentação de caracteres podem dificultar a comparação visual. O revisor relatou como principal dificuldade a necessidade de consultar diferentes locais e cruzar informações entre PDF, planilha e JSONL.
- Embora a conferência tenha sido realizada manualmente, permanece a possibilidade residual de erro humano, especialmente pela natureza pouco amigável do JSONL para inspeção visual. As taxas devem ser interpretadas como resultado da revisão declarada, não como garantia absoluta de ausência de erro.
- A validação do script confirma consistência estrutural da planilha (amostra, campos, datas, páginas e categorias), mas não comprova por si só que a comparação humana ocorreu corretamente.
- Os valores `answer`, `competencies` e `knowledge_objects` não fizeram parte dos seis campos avaliados e não podem ser considerados validados por esta auditoria.

## 7. Reprodutibilidade

Com os PDFs oficiais presentes em `data/raw/` e as dependências instaladas, os comandos usados para preparar fontes e gerar as extrações são:

```bash
python -m scripts.prepare_50_sources
python -m scripts.extract_pdf --pdf data/raw/2023_PV_enfermagem.pdf --year 2023 --course Enfermagem --area Saúde --section auto --source-url https://download.inep.gov.br/enade/provas_e_gabaritos/2023_PV_enfermagem.pdf --output data/output/2023_enfermagem.jsonl
python -m scripts.extract_pdf --pdf data/raw/2023_PV_fisioterapia.pdf --year 2023 --course Fisioterapia --area Saúde --section auto --source-url https://download.inep.gov.br/enade/provas_e_gabaritos/2023_PV_fisioterapia.pdf --output data/output/2023_fisioterapia.jsonl
python -m scripts.validation_50 report --input evidence/validation_50_reviewed.csv --output evidence/validation_50_results.json
```

Os PDFs e JSONL são artefatos locais de processamento e devem respeitar as regras de versionamento do repositório. A planilha revisada e o JSON de resultados constituem as evidências centrais da auditoria.

## 8. Conclusão

A auditoria manual de 50 questões objetivas do ENADE 2023 foi registrada: 25 de Enfermagem e 25 de Fisioterapia. Na amostra, as taxas foram de 100% para número, seção, tipo e páginas; 96% para enunciado; e 88% para alternativas. A taxa de registros com os seis campos simultaneamente corretos foi de 88% (44/50).

Os erros mais relevantes envolveram a incorporação de legendas, rótulos e valores de gráficos às alternativas, além da transferência de trechos para a alternativa E nas questões 01. Assim, a extração textual e a identificação estrutural demonstraram bom resultado nos campos básicos avaliados, mas a segmentação de alternativas ainda apresenta limitações diante de conteúdo gráfico e layouts heterogêneos.

A evidência atende à exigência de medir a qualidade em uma amostra manual de pelo menos 50 questões, dentro do escopo e das limitações descritos. Não se deve interpretar o resultado como validação de questões discursivas, gabaritos, imagens ou de todo o acervo histórico.