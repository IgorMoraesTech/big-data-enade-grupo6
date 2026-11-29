# TP2-21 — Preparação dos clientes Kafka para Kerberos (SASL/GSSAPI)

## Estado

**RF22 parcialmente demonstrado: autenticação real entre um cliente e um broker Kafka em laboratório isolado.** O workflow [Kerberos GSSAPI #46230714093](https://github.com/IgorMoraesTech/big-data-enade-grupo6/actions/runs/46230714093) passou com ticket MIT Kerberos, rejeição de principal inválido e round-trip Kafka autenticado. A implementação **não modifica** o `docker-compose.yml` principal, que continua em PLAINTEXT; o **RF22 completo ainda não está cumprido**, porque faltam TLS, integração com API/consumidor e Elasticsearch.

O arquivo `app/kafka_security.py` centraliza opções do `confluent_kafka` para produtor, consumidor, DLQ e scripts auxiliares. Todos os pontos principais de produção e consumo utilizam a mesma função, com configuração por ambiente, sem segredos no código. Os testes verificam somente montagem de opções, arquivos e falhas de configuração.

## Contrato de configuração

| Variável | Uso |
|---|---|
| `KAFKA_SECURITY_PROTOCOL` | `PLAINTEXT` (padrão), `SSL`, `SASL_PLAINTEXT` ou `SASL_SSL` |
| `KAFKA_SASL_MECHANISM` | `GSSAPI` obrigatório nos modos SASL |
| `KAFKA_KERBEROS_SERVICE_NAME` | Serviço Kerberos do broker, padrão `kafka` |
| `KAFKA_KERBEROS_PRINCIPAL` | Principal do cliente que existe no KDC |
| `KAFKA_KERBEROS_KEYTAB` | Caminho **dentro do container** para keytab existente e montado de modo somente leitura |
| `KAFKA_KERBEROS_KINIT_CMD` | Opcional: comando de aquisição/renovação do ticket pelo cliente librdkafka |
| `KAFKA_SSL_CA_LOCATION` | Opcional: CA verificada do listener TLS |

**Ainda não implementado no ambiente padrão:** KDC, realm e DNS para o pipeline principal; principals e keytabs de todos os serviços; Kafka principal com listener SASL/GSSAPI; conexão real de API/consumidor/Elasticsearch autenticados, além de proteção TLS. O KDC, as keytabs e o handshake Kafka foram demonstrados **somente no laboratório isolado**, portanto alterar isoladamente `KAFKA_SECURITY_PROTOCOL` no `.env` do Compose principal causará falha, **não habilitará Kerberos**.

**Elasticsearch:** o realm nativo Kerberos do Elasticsearch pode exigir licença paga superior à Basic (conferir o contrato e a matriz de licenças da versão instalada antes de ativar). Portanto, a autenticação mútua Kafka–Elasticsearch/serviços não pode ser declarada implementada por essa mudança. Um proxy ou outro mecanismo não deve ser apresentado como equivalente sem autorização explícita do enunciado.

## Teste unitário reproduzível

```bash
python -m pytest -q tests/test_kafka_security.py
python -m pytest -q
```

O teste cria keytabs **fictícias e inválidas criptograficamente** para verificar a exigência de arquivo e passagem dos caminhos. Isso **não demonstra** autenticação nem criptografia. O Docker E2E do projeto testa a rota padrão PLAINTEXT; nenhum teste do CI atual exercita um KDC.

## Segurança e decisões

- Nunca commitar keytabs, senhas, tickets Kerberos, certificados privados ou arquivos de configuração com segredo.
- Não usar `SASL_PLAINTEXT` em ambientes sem isolamento e proteção de transporte.
- Para implantação real, preferir `SASL_SSL` com validação de certificado.
- Não expor o Compose do laboratório ou as credenciais LDAP demonstrativas à internet.
- Se o projeto não contar com licença/capacidade para cumprir o RF22, registrar a lacuna como não conformidade e seu impacto no relatório.

**Próxima verificação para fechar a issue #21:** estender a autenticação GSSAPI já comprovada no laboratório ao consumidor, produtor e broker **do fluxo principal**, configurar confidencialidade TLS, autenticar as integrações exigidas com Elasticsearch (respeitando licença e API) e demonstrar sucesso/negação no conjunto. Enquanto isso, manter a issue aberta.


## Laboratório real separado: MIT KDC → Kafka SASL/GSSAPI

Uma configuração adicional **opcional**, em `docker-compose.kerberos.yml`, prepara um KDC MIT e um broker Apache Kafka 3.9.1 com listener **SASL_PLAINTEXT + GSSAPI**. O cliente em `scripts/smoke_kerberos_gssapi.py` obtém um ticket real via `kinit -k`, confirma que um principal inexistente é rejeitado e envia/consome uma mensagem sintética pelo Kafka autenticado. O workflow `.github/workflows/kerberos-lab.yml` verifica esse circuito na CI; a configuração principal `docker-compose.yml` permanece intocada.

Executar separadamente:

    docker compose -f docker-compose.kerberos.yml up --build -d kdc kafka-lab
    docker compose -f docker-compose.kerberos.yml run --build --rm kerberos-client
    docker compose -f docker-compose.kerberos.yml down -v --remove-orphans

**As credenciais não são versionadas.** O KDC gera uma senha mestra aleatória e principals/keytabs no primeiro início; os arquivos sensíveis ficam em volumes Docker separados e são destruídos com `down -v`. Keytabs de broker e cliente não são compartilhados entre si. Nenhuma porta do laboratório é publicada no host. Os arquivos `krb5.conf`, `kdc.conf` e JAAS são configurações sem credenciais.

**Não equivale ao RF22 completo:** SASL_PLAINTEXT autentica, mas **não criptografa o tráfego**; ainda faltam TLS (`SASL_SSL`), identidades e autenticação mutual entre API/consumidor/Elasticsearch no pipeline principal, e autorização conforme a licença do Elasticsearch. Não expor o laboratório à internet. A issue #21 só deve fechar após demonstrar a integração do conjunto exigido e autenticação negativa, não simplesmente por sucesso do ensaio Kafka.
