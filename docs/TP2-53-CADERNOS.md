# TP2-53 — múltiplos cadernos e modalidades

## motivo

as edições do enade podem ter mais de uma prova e gabarito do mesmo curso/ano. a chave antiga `(ano, curso, tipo_documento)` rejeitava cadernos legítimos e poderia sobrescrever entradas no catálogo de downloads.

## contrato de inventário

o manifesto `data/manifest.csv` mantém as colunas originais e adiciona **duas colunas ao final**:

- `modalidade`: modalidade da edição, quando aplicável. preenchimento livre e consistente com a nomenclatura da fonte oficial; não inferir modalidade inexistente.
- `caderno`: código/versão de prova e gabarito correspondente, quando aplicável. usar a mesma identificação para os documentos do mesmo caderno.

chave lógica: `(ano, curso, tipo_documento, modalidade, caderno)`. a comparação de modalidade/caderno ignora diferenças entre maiúsculas e minúsculas e espaços externos; duplicatas da mesma combinação são rejeitadas.

o **vínculo** entre uma prova e seu gabarito é o grupo `(ano, curso, modalidade, caderno)`, diferenciando o `tipo_documento`. o sistema permite manifesto parcialmente preenchido (por exemplo, gabarito ainda não encontrado), mas não afirma que um pareamento existe se o registro estiver ausente. cada documento disponível deve ter URL e nome local distintos, para não sobrescrever arquivos.

## compatibilidade e migração

- os **oito** registros de enfermagem e fisioterapia 2023 mantêm URLs, hashes, nomes e categorias; as duas novas colunas ficam vazias (uma versão implícita).
- `evidence/download_catalog.csv` também recebeu `modalidade` e `caderno` vazios nos registros 2023.
- o downloader lê tanto catálogos antigos de 11 colunas quanto o novo de 13 colunas, preenchendo as variantes com valores vazios e gravando o novo esquema.
- manifestos externos antigos de nove colunas devem acrescentar manualmente o cabeçalho `modalidade,caderno` e duas células vazias por linha; o inventário exige o esquema novo para impedir identificação ambígua.
- a exportação do extrator `scripts/extract_enade.py` já usa o `source_pdf` e o hash de origem para formar IDs de questões; com URLs distintas por caderno, IDs distintos se mantêm. não foram alterados o extrator nem o schema dos documentos do índice.

## testes

```bash
python -m pytest -q tests/test_inventory_enade.py tests/test_download_enade.py tests/test_multibooklet.py
python -m pytest -q
```

a fixture de teste simula 5 cadernos com 5 provas e 5 gabaritos, incluindo o download com `httpx.MockTransport`, sem acessar o inep. testa colisões de identificadores, urls e nomes, além do catálogo legado.

## limites

- testes com dados **fictícios** para variantes 2025: não comprovam disponibilidade, pareamento real ou integridade de provas oficiais de 2025;
- não amplia a coleta do acervo, não baixa documentos reais 2025 e não altera a revisão manual de 50 questões da edição 2023;
- modalidade/caderno só são confiáveis se foram conferidos no inventário oficial.
