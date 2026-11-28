# TP2-21 — Preparação dos clientes Kafka para Kerberos (SASL/GSSAPI)

## Estado

**Parcialmente implementado: configuração de CLIENTES, não autenticação mútua comprovada.** A implementação não modifica `docker-compose.yml` e o ambiente padrão continua **PLAINTEXT, privado e inseguro para produção**. O requisito RF22 de Kerberos entre os serviços **não está cumprido**.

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

**Requisitos externos ainda não implementados:** servidor KDC, realm e DNS corretos; principals para broker e clientes; keytabs secretas entregues por volume/secret manager fora do Git; Kafka com listener SASL/GSSAPI e JAAS/Krb5; handshake Kerberos real; proteção TLS adequada; cliente de teste autenticando e falhando com credenciais inválidas. Sem esses itens, ativar `SASL_SSL` causará erro, **não habilitará Kerberos**.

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

**Próxima verificação necessária para fechar a issue #21:** levantar um broker SASL/GSSAPI e KDC efetivos num ambiente isolado, confirmar sucesso/negação do handshake e validar a parte aplicável ao Elasticsearch. Enquanto isso, manter a issue aberta.
