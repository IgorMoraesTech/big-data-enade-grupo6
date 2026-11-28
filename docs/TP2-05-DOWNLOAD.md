# Download e catalogação dos PDFs do ENADE

## Objetivo

Automatizar o download dos documentos oficiais identificados pelo inventário do ENADE, mantendo os arquivos organizados localmente e registrando metadados suficientes para rastrear sua origem e verificar sua integridade.

O processo utiliza o manifesto `data/manifest.csv`, gerado e mantido pelo inventário do acervo.

## Execução

Na raiz do repositório, com o ambiente Python ativado e as dependências instaladas:

```bash
python -m scripts.download_enade
```

O comando lê o manifesto, identifica os documentos com URL disponível, realiza os downloads necessários e atualiza o catálogo de metadados.

Para forçar o download novamente, mesmo quando já existir uma cópia local válida:

```bash
python -m scripts.download_enade --force
```

Também é possível configurar o número de tentativas e o timeout:

```bash
python -m scripts.download_enade --retries 5 --timeout 60
```

Os parâmetros disponíveis são:

| Parâmetro | Descrição | Padrão |
|---|---|---|
| `--manifest` | Caminho do manifesto de entrada | `data/manifest.csv` |
| `--raw-dir` | Diretório de armazenamento dos PDFs | `data/raw/` |
| `--catalog` | Caminho do catálogo de metadados | `evidence/download_catalog.csv` |
| `--retries` | Número máximo de tentativas por documento | `3` |
| `--timeout` | Tempo limite de requisição em segundos | `30` |
| `--force` | Força novo download de arquivos já existentes | Desativado |

## Organização dos arquivos

Os documentos baixados são armazenados em:

```text
data/
└── raw/
    ├── documento_1.pdf
    ├── documento_2.pdf
    └── ...
```

Os metadados de origem e integridade são registrados separadamente em:

```text
evidence/
└── download_catalog.csv
```

O catálogo pode ser versionado no Git sem incluir os arquivos PDF. Os documentos brutos permanecem fora do controle de versão, conforme as regras de `.gitignore`.

## Metadados registrados

Cada registro do catálogo contém:

| Campo | Descrição |
|---|---|
| `ano` | Ano da edição do ENADE |
| `curso` | Curso relacionado ao documento |
| `area` | Área de conhecimento |
| `tipo_documento` | Tipo do documento: prova, gabarito, padrão de resposta ou diretriz |
| `formato` | Formato do arquivo |
| `url_origem` | URL oficial de origem |
| `nome_arquivo` | Nome do arquivo armazenado localmente |
| `sha256` | Hash SHA-256 para verificação de integridade |
| `tamanho_bytes` | Tamanho do arquivo em bytes |
| `metodo_obtencao` | Método pelo qual o arquivo foi obtido |
| `data_registro_utc` | Data e hora do registro em UTC |
| `modalidade` | Modalidade da prova, quando aplicável |
| `caderno` | Identificador da versão/caderno, quando aplicável |

O hash SHA-256 permite identificar alterações no conteúdo do arquivo. A URL oficial e o nome local permitem rastrear a origem do documento.

A rastreabilidade até uma página específica deve ser preservada também nos registros produzidos pelas etapas posteriores de extração e processamento, que devem associar cada questão ao arquivo PDF de origem e à respectiva página.

## Estratégia de download e tratamento de falhas

O downloader utiliza requisições HTTP com timeout configurável e número controlado de tentativas.

São tratados como erros potencialmente temporários:

- Falhas de conexão e de transporte HTTP.
- Timeout de requisição.
- Respostas HTTP 408, 425 e 429.
- Respostas HTTP da família 5xx.

As novas tentativas utilizam intervalo de espera progressivo (*backoff*).

Respostas HTTP de erro não consideradas temporárias não são repetidas desnecessariamente.

Cada download é realizado inicialmente em um arquivo temporário com extensão `.part`. O arquivo só substitui o destino definitivo depois que o conteúdo é recebido e validado. Isso evita deixar arquivos incompletos como se fossem documentos válidos.

## Validação dos arquivos

Antes de concluir o download, o conteúdo é verificado:

- O arquivo não pode estar vazio.
- Arquivos PDF devem apresentar a assinatura `%PDF-`.
- Respostas contendo conteúdo HTML no lugar do documento são rejeitadas.
- Formatos não suportados são rejeitados.
- O tamanho máximo permitido é de 40 MiB.

Arquivos inválidos não são considerados downloads concluídos. O processo tenta novamente quando o erro é recuperável e registra a falha quando as tentativas se esgotam.

## Prevenção de duplicidade

A identificação lógica de um documento utiliza a combinação:

```text
(ano, curso, tipo_documento, modalidade, caderno)
```

O manifesto deve conter apenas um registro para cada combinação. As colunas `modalidade` e `caderno` ficam vazias nos oito registros de 2023 e devem identificar explicitamente os cadernos quando há múltiplas versões. O downloader usa os mesmos campos na chave do catálogo e suporta leitura de catálogos antigos sem essas duas colunas (migrados com valores vazios). Para variantes diferentes, nomes locais e URLs devem ser distintos.

Quando um arquivo local já existe e passa pela validação, o downloader pode reutilizá-lo, recalculando seu hash e atualizando os metadados, em vez de realizar outra requisição.

A opção `--force` desativa esse reaproveitamento e solicita um novo download.

O catálogo mantém um único registro por documento identificado, evitando a multiplicação de entradas em execuções sucessivas.

## Métodos de obtenção

O campo `metodo_obtencao` diferencia os arquivos efetivamente baixados por HTTP daqueles reaproveitados localmente sem comprovação de origem pelo download atual.

- `download_http`: documento obtido por requisição HTTP.
- `reutilizado_local_sem_comprovacao_de_origem`: arquivo local válido reaproveitado sem comprovação de que foi obtido pela execução atual.

Essa distinção evita atribuir ao processo de download uma origem que não foi comprovada.

## Testes

Os testes automatizados do downloader utilizam transporte HTTP simulado, permitindo verificar cenários de sucesso e falha sem depender da disponibilidade do servidor externo.

Para executar os testes específicos:

```bash
python -m pytest -q tests/test_inventory_enade.py tests/test_download_enade.py
```

Para executar toda a suíte:

```bash
python -m pytest -q
```

Para testar o reaproveitamento dos arquivos locais:

```bash
python -m scripts.download_enade
```

Para testar um novo download dos documentos:

```bash
python -m scripts.download_enade --force
```

## Evidências de execução

Os resultados das execuções devem ser registrados com os comandos utilizados, a quantidade de documentos identificados, baixados, reutilizados, catalogados e as falhas encontradas.

Uma execução sem falhas deve apresentar:

- Zero falhas de download.
- Um registro de catálogo para cada documento processado com sucesso.
- Hash SHA-256 e tamanho registrados para cada arquivo.
- Arquivos PDF válidos no diretório `data/raw/`.

Os resultados efetivamente obtidos devem ser documentados com a data da execução. Não se deve considerar uma tentativa como bem-sucedida sem verificar sua saída.

## Limitações conhecidas

O download depende da disponibilidade dos servidores oficiais do INEP/RIEP. Instabilidades ou encerramentos de conexão no servidor externo podem impedir a obtenção de documentos, mesmo quando as URLs estão corretas.

Os testes automatizados simulam respostas HTTP e não garantem disponibilidade permanente dos servidores oficiais.

Os PDFs são armazenados localmente e não são enviados ao Git. Portanto, ambientes de CI ou outras máquinas precisam executar o downloader para obter os documentos.

O inventário atualmente utilizado representa o conjunto de documentos registrado no manifesto do projeto. A quantidade de arquivos obtidos não deve ser interpretada como comprovação de cobertura integral de todas as edições e cursos do ENADE.

O catálogo registra a procedência e a integridade dos PDFs. A identificação de páginas específicas é responsabilidade das etapas de extração e estruturação das questões.
