# Revisão editorial do relatório técnico SBC

**Issue relacionada:** [#59 — revisão textual e bibliográfica](https://github.com/IgorMoraesTech/big-data-enade-grupo6/issues/59)  
**Relatório revisado:** `docs/artigo_sbc_tp2.tex`  
**Referências internas consultadas:** `docs/REPORT_OUTLINE.md`, `docs/ARTIGO_SBC_LEIA-ME.md`, `docs/TP2-24-METRICS.md`, `docs/VALIDACAO_50.md`, `docs/TEAM.md`, código da API e arquivos de evidência.  
**Data da revisão:** 29/11/2026.

## 1. Resultado geral

O rascunho apresenta boa organização técnica, mantém as limitações do protótipo explícitas e, em geral, diferencia corretamente os testes com dados sintéticos, a integração de duas questões oficiais transcritas e a revisão humana declarada de 50 questões objetivas. As métricas de latência, cache e recuperação Kafka estão acompanhadas de ressalvas metodológicas importantes.

As sugestões abaixo são editoriais e de completude documental. Não implicam alteração de código, métricas, resultados ou do arquivo `artigo_sbc_tp2.tex`. Antes de incorporar qualquer informação, os autores devem confirmar que ela corresponde à implementação e às contribuições reais do grupo.

## 2. Sugestões por seção

### Resumo e Abstract

- **Trecho:** “Testes automatizados demonstraram publicação e recuperação de duas questões oficiais transcritas...”  
  **Sugestão:** manter a expressão “previamente transcritas” ou “transcritas manualmente” também no resumo em português e no abstract, para não dar a entender que as duas questões foram extraídas automaticamente dos PDFs durante o teste de integração.
- **Trecho:** “Um ensaio controlado com 80 registros sintéticos...”  
  **Sugestão:** substituir “controlado” por “ensaio de recuperação com carga sintética” ou esclarecer imediatamente que se trata de um cenário controlado de laboratório, sem representar teste de capacidade máxima. O próprio texto informa que o tempo inclui reinício e observação.
- **Trecho:** “A revisão humana declarada de 50 questões...”  
  **Sugestão:** manter “declarada” e explicitar que foi realizada por um único revisor, conforme `docs/VALIDACAO_50.md`. Isso evita que o resumo sugira validação independente ou revisão por pares.
- **Trecho:** “Kerberos não protege o pipeline principal.”  
  **Sugestão:** preferir “A demonstração Kerberos permanece isolada e não autentica o pipeline principal”, formulação mais específica e alinhada à seção de segurança.

### 1. Introdução

- **Trecho:** lista das seis contribuições verificadas.  
  **Sugestão:** manter a distinção entre “interface pública”, “autenticação de laboratório” e “medições com carga sintética”. Evitar resumir esses itens como funcionalidades completas ou prontas para produção.
- **Trecho:** “cache Redis” e “autenticação de laboratório via LDAP”.  
  **Sugestão:** antecipar, em uma frase curta, que o cache foi medido em dois cenários de consulta diferentes e que a comparação não isola o efeito causal do Redis. A ressalva aparece depois, mas é relevante para interpretar as contribuições desde a introdução.

### 2. Arquitetura do Protótipo

- **Trecho:** “A seleção de Kafka para mensageria, Elasticsearch para recuperação textual e Redis para estado temporário segue os papéis dessas ferramentas descritos em suas documentações”.  
  **Sugestão:** a frase está clara, mas pode ser mais direta: “Kafka é empregado na mensageria, Elasticsearch na indexação e recuperação textual, e Redis no armazenamento temporário de resultados e seleções”.
- **Trecho:** descrição da topologia com um broker, um shard primário e nenhuma réplica.  
  **Sugestão:** manter os números e a limitação de disponibilidade juntos no mesmo parágrafo. Eles explicam por que os resultados são restritos ao laboratório de nó único.

### 3. Coleta, Estruturação e Rastreabilidade

- **Trecho:** “O inventário de Enfermagem e Fisioterapia, edição 2023, contém oito documentos...” e Tabela 1.  
  **Sugestão:** esclarecer na legenda ou no texto que os oito PDFs catalogados incluem provas, gabaritos, padrões de resposta e diretrizes, enquanto os 80 registros extraídos correspondem às duas provas. Sem essa distinção, pode parecer que os oito PDFs foram todos processados pelo extrator.
- **Trecho:** “As 80 linhas satisfazem o contrato JSON”.  
  **Sugestão:** trocar “linhas” por “registros”, termo mais adequado ao objeto descrito e consistente com o restante do artigo.
- **Trecho:** “Em 111 casos, havia pelo menos uma questão extraída na mesma página”.  
  **Sugestão:** explicitar que essa coincidência de página não comprova associação correta entre a mídia e uma questão específica. A ressalva já aparece na frase seguinte; aproximá-las torna a leitura mais fluida.
- **Trecho:** “Três objetos de conhecimento foram vinculados manualmente...”  
  **Sugestão:** indicar que essa anotação é pontual e não representa classificação completa das competências e objetos de conhecimento do acervo. O texto já informa que as demais competências continuam sem classificação; vale deixar as duas limitações lado a lado.
- **Trecho:** parágrafos sobre testes sintéticos, auditoria automatizada dos PDFs oficiais e revisão humana de 50 questões.  
  **Sugestão:** organizar explicitamente em três evidências diferentes: (1) testes sintéticos de segmentação; (2) auditoria automatizada de integridade/rastreabilidade dos PDFs; (3) revisão humana dos 50 itens. Isso reduz o risco de o leitor interpretar uma evidência como substituta da outra.

### 4. Mensageria e Indexação

- **Trecho:** “Essa arquitetura fornece comportamento compatível com entrega at-least-once...”  
  **Sugestão:** na primeira ocorrência, escrever “entrega pelo menos uma vez (`at-least-once`)” e manter o termo em inglês entre parênteses. Isso facilita a leitura sem perder precisão técnica.
- **Trecho:** “dead-letter queue (DLQ)”.  
  **Sugestão:** apresentar como “fila de mensagens não processáveis (`dead-letter queue`, DLQ)” na primeira ocorrência e usar apenas “DLQ” nas seguintes.

### 5. Busca, Cache e Interface

- **Organização:** o conteúdo desta seção reúne dois tópicos que aparecem como seções mínimas distintas no roteiro do relatório: **Busca e API** e **Cache e Sessão**.  
  **Sugestão:** dividir o conteúdo em duas seções, preservando os parágrafos existentes:
  1. **Busca e API:** índice, analisador PT-BR, filtros, paginação, realce, endpoints e teste com as duas questões oficiais.
  2. **Cache e Sessão:** armazenamento Redis, TTL, invalidação, seleção/carrinho e exportações.
  
  Essa separação também alinha a estrutura do artigo às 12 seções listadas na issue #25 e em `docs/REPORT_OUTLINE.md`, sem exigir novos resultados.
- **Trecho:** “A API expõe busca textual, filtros por ano, curso, área, seção, tipo e competência...”  
  **Sugestão:** mencionar, se a equipe confirmar que está habilitado no ambiente de entrega, que o FastAPI disponibiliza documentação interativa OpenAPI/Swagger em `/docs`. O código atual instancia FastAPI sem desabilitar a documentação padrão; ainda assim, a disponibilidade no ambiente final deve ser conferida antes de afirmar isso no artigo.
- **Trecho:** “Redis armazena resultados temporários de busca [...] também persiste seleções da sessão com expiração.”  
  **Sugestão:** detalhar a sessão de seleção/carrinho com os parâmetros já definidos no código: cookie anônimo `enade_cart_session`, expiração de 24 horas e limite de 30 questões. Diferenciar essa sessão da sessão de autenticação LDAP, cujo prazo é de uma hora. Esses valores foram conferidos em `app/cart.py` e `app/auth.py`; confirmar que correspondem à versão que será apresentada.
- **Trecho:** “A busca pública não devolve gabaritos.”  
  **Sugestão:** complementar que a consulta e as exportações públicas omitem as respostas, enquanto os endpoints específicos de professor exigem autenticação e autorização. Isso evita a impressão de que o sistema não possui qualquer fluxo autorizado de consulta a gabaritos.

### 6. Autenticação e Autorização

- **Organização:** o título atual descreve corretamente o conteúdo, mas a issue #25 e o roteiro usam o título “Segurança”.  
  **Sugestão:** considerar o título “Segurança: autenticação e autorização” para facilitar a correspondência com o requisito.
- **Trecho:** descrição do teste Kerberos em topologia isolada.  
  **Sugestão:** manter em frases distintas (a) o que foi demonstrado no laboratório Kafka/Kerberos e (b) o que continua ausente no pipeline principal. Não resumir o resultado como “Kerberos implementado” sem qualificação.
- **Trecho:** “nenhuma topologia descrita é apropriada à exposição pública”.  
  **Sugestão:** manter a advertência em destaque. Ela é importante e não deve ser removida para encurtar o texto.

### 7. Avaliação Experimental

- **Trecho:** tabela de latência HTTP.  
  **Sugestão:** manter a unidade “ms” no título/legenda e deixar explícito que são 30 requisições sequenciais por cenário. A diferença entre os termos de busca deve continuar destacada, pois impede atribuir toda a diferença de latência exclusivamente ao cache.
- **Trecho:** cálculo de 11,456 documentos/s.  
  **Sugestão:** usar sempre “taxa observada de recuperação/drenagem do lote” e evitar “vazão do sistema” sem qualificação. O tempo inclui reinício do contêiner, polling e confirmação de visibilidade no Elasticsearch.
- **Trecho:** “A soma dos 50 registros foi reconciliada com o JSON de resultados”.  
  **Sugestão:** acrescentar que a revisão foi feita por um único revisor e que a validação do script verifica a consistência dos registros, não a correção independente da avaliação humana. Essa limitação já consta em `docs/VALIDACAO_50.md`.
- **Trecho:** “Em etapa posterior, os seis casos com divergência receberam reparos conservadores...”  
  **Sugestão:** manter a frase imediatamente seguida da ressalva de que os reparos não equivalem a uma nova revisão humana e não alteram a taxa histórica de 88%. Essa distinção é essencial e está correta no rascunho.

### 8. Gargalos, Decisões e Lições Aprendidas

- **Trecho:** parágrafo sobre extração de PDFs, cache e topologia de nó único.  
  **Sugestão:** relacionar cada gargalo à consequência observada: segmentação de conteúdo visual, comparação de cache sem isolamento de variável e ausência de alta disponibilidade. Evitar repetir aqui todos os números já apresentados na avaliação.

### 9. Conclusão

- **Trecho:** “O protótipo integra Kafka, Elasticsearch, FastAPI, Redis, OpenLDAP e interface web.”  
  **Sugestão:** manter “protótipo” e evitar adjetivos como “completo”, “robusto” ou “pronto para produção”. A conclusão deve sintetizar apenas o que foi demonstrado nos testes descritos.
- **Trecho:** resumo das pendências.  
  **Sugestão:** organizar os trabalhos futuros em três grupos: ampliação/qualidade do acervo; segurança e integração entre serviços; avaliação experimental com amostras e cenários maiores. Isso torna o encerramento mais objetivo.

### 10. Divisão de Tarefas e Uso de IA

- **Trecho:** “Jonas Miguel de Oliveira Costa e Pedro Henrique Holanda de Oliveira Bezerra constam como integrantes do grupo; suas tarefas específicas não estão identificadas nos PRs examinados...”  
  **Sugestão:** solicitar confirmação direta aos dois integrantes e registrar as contribuições efetivamente realizadas (incluindo atividades fora do GitHub, se houver). Não atribuir tarefas por inferência.
- **Trecho:** “Maria Sharon Silva Oliveira (...) ficou responsável pela revisão textual e bibliográfica do artigo (issue #59), ainda não concluída nos registros examinados.”  
  **Sugestão:** atualizar o status somente depois da aprovação do PR desta revisão. Enquanto o PR estiver em análise, manter a informação de que a revisão foi registrada e aguarda validação; não declarar a issue #59 concluída antes da conferência do arquivo.
- **Trecho:** declaração de uso de IA generativa.  
  **Sugestão:** confirmar com todos os autores se a descrição das atividades, do modelo utilizado e da ausência de custo mensurável representa o uso real da equipe. O próprio texto informa que modelos de interações anteriores não foram sistematicamente registrados; manter essa limitação, sem tentar reconstruir dados que não foram registrados.
- **Trecho:** autores e contatos no cabeçalho.  
  **Sugestão:** confirmar com cada integrante a grafia oficial do nome, o e-mail e a filiação. Padronizar o uso de maiúsculas/minúsculas nos sobrenomes e nas partículas (“da”, “de”, “dos”) conforme a forma informada por cada autor, sem alterar nomes por suposição.

## 3. Repetições, clareza e pontos de atenção

1. **Limitações de cobertura repetidas:** a ressalva de que o protótipo não representa o acervo integral aparece na introdução, coleta, teste com duas questões, avaliação e conclusão. A repetição é útil em pontos metodológicos, mas pode ser reduzida na introdução e na conclusão, mantendo a explicação completa na seção de coleta/avaliação.
2. **Três tipos de validação:** manter sempre separados os testes sintéticos, a auditoria automatizada de PDFs oficiais e a revisão humana de 50 questões. Eles verificam propriedades diferentes.
3. **Cache:** não chamar a comparação de “teste de ganho de desempenho causado pelo Redis”. O próprio relatório reconhece que os termos de busca mudam entre cenários; a formulação atual é prudente e deve ser preservada.
4. **Segurança:** evitar qualquer frase que possa sugerir que Kerberos protege Kafka, Elasticsearch, LDAP e API em conjunto. A demonstração descrita é isolada e usa SASL_PLAINTEXT, sem confidencialidade TLS.
5. **Gabaritos:** distinguir a busca/exportação pública, que não expõe respostas, dos endpoints restritos a professor.
6. **Inventário e extração:** explicar que “oito PDFs catalogados” não significa oito provas processadas. O recorte extraído corresponde às duas provas de Enfermagem e Fisioterapia.
7. **Divisão de tarefas:** a redação atual é transparente ao não inventar contribuições para dois integrantes. A pendência é obter confirmação dos próprios autores antes da versão submetida.

## 4. Conferência das seções exigidas

A comparação foi feita com os 12 tópicos da issue #25 e com `docs/REPORT_OUTLINE.md`. O conteúdo técnico dos tópicos está, em geral, presente; a principal lacuna de organização é a junção de Busca/API e Cache/Sessão em uma única seção.

| Tópico exigido | Situação no rascunho | Sugestão |
|---|---|---|
| Resumo/Abstract | Presente | Manter as ressalvas sobre amostras e limites |
| Introdução | Presente | Manter contribuições proporcionais às evidências |
| Arquitetura | Presente | Sem lacuna estrutural identificada |
| Coleta/Engenharia | Presente | Distinguir inventário, extração e validação |
| Kafka/Elasticsearch | Presente em “Mensageria e Indexação” | Considerar título alinhado ao roteiro |
| Busca/API | Presente dentro de “Busca, Cache e Interface” | Separar em seção própria; mencionar `/docs` se confirmado |
| Cache/Sessão | Presente dentro de “Busca, Cache e Interface” | Separar em seção própria e explicitar os parâmetros já implementados |
| Segurança | Presente em “Autenticação e Autorização” | Considerar título alinhado ao roteiro |
| Avaliação Experimental | Presente | Preservar método, unidades e limitações |
| Gargalos/Lições Aprendidas | Presente | Reduzir repetição de resultados |
| Conclusão | Presente | Sintetizar resultados e pendências |
| Divisão de Tarefas | Parcial | Confirmar contribuições reais de todos os integrantes |

**Pendências de conteúdo a confirmar, sem inventar dados:** contribuições efetivas de Jonas e Pedro; confirmação final dos nomes, e-mails e filiações; informações de uso de IA exigidas pelo professor; disponibilidade da documentação OpenAPI/Swagger no ambiente de entrega.

**Limitação da conferência do enunciado:** não foi localizado no repositório um arquivo independente com o enunciado integral do professor. A checagem estrutural acima utiliza os critérios registrados na issue #25, o roteiro `docs/REPORT_OUTLINE.md` e as instruções de revisão em `docs/ARTIGO_SBC_LEIA-ME.md`. Se houver PDF ou documento externo do enunciado, a conferência final deve ser feita contra esse material.

## 5. Referências e links

### Referências bibliográficas existentes

| Referência no artigo | Conferência | Recomendação |
|---|---|---|
| INEP — provas e gabaritos ENADE 2023 | O endereço da edição 2023 está acessível e apresenta as áreas de Enfermagem e Fisioterapia, além das opções de prova, gabarito e padrão de resposta. | Manter a página específica de 2023 e conferir se os PDFs citados correspondem aos arquivos realmente utilizados. |
| Apache Kafka Documentation | O endereço oficial está acessível. | Preferir a documentação da versão utilizada no laboratório (Kafka 3.9.1), em vez de uma página genérica que pode apontar para versão mais recente. |
| Elasticsearch documentation hub | O endereço oficial está acessível, mas a página atual direciona para documentação recente da linha 9.x. | O Compose fixa Elasticsearch 8.17.9; substituir ou complementar por documentação da série 8.17, se a referência sustentar detalhes específicos de configuração ou API dessa versão. |
| Redis Documentation | O endereço oficial está acessível. | O Compose utiliza Redis 7.4; quando a referência apoiar detalhes de comandos ou expiração, apontar para documentação compatível com a versão usada. |
| FastAPI Documentation | O endereço oficial está acessível. | Manter; se a afirmação tratar especificamente de OpenAPI/Swagger, usar a página oficial de documentação interativa. |
| Repositório do Grupo 6 | O endereço está acessível. | Para sustentar contribuições individuais, preferir citar PRs/commits específicos e confirmação dos autores, não apenas a página inicial do repositório. |

### Links de evidência no corpo do artigo

- Os links do GitHub Actions são pertinentes como evidências de execução, mas a revisão editorial não substitui a inspeção dos logs e artefatos de cada execução.
- Antes da submissão, abrir cada execução citada e conferir se o job terminou com sucesso, se o artefato continua disponível e se os resultados apresentados correspondem exatamente à afirmação do parágrafo.
- Atenção especial às execuções `46219440817`, `46230021007`, `46230809262`, `46202793628` e `46230315970`. Não trocar URLs por outras execuções sem atualizar a correspondência entre afirmação e evidência.
- As datas de acesso registradas como 29 nov. 2026 são coerentes com a data desta revisão; atualizá-las se a versão final for consultada em outra data.

### Referências técnicas que podem exigir complemento

O artigo menciona PyMuPDF, Pydantic, OpenLDAP, Docker Compose e MIT Kerberos, mas a bibliografia atual não contém referências específicas para todos esses componentes. Verificar com o enunciado e com a orientação do professor se é necessário citar suas documentações oficiais. Se for necessário, incluir apenas fontes efetivamente consultadas, com versão e data de acesso; não adicionar referências por preenchimento automático.

## 6. Checklist para a equipe antes da versão final

- [ ] Separar as seções “Busca e API” e “Cache e Sessão”.
- [ ] Confirmar se a documentação OpenAPI/Swagger está disponível no ambiente de entrega.
- [ ] Confirmar os dados de sessão/carrinho e distingui-los da sessão LDAP.
- [ ] Esclarecer a diferença entre os oito PDFs catalogados e as duas provas efetivamente extraídas.
- [ ] Confirmar nomes, e-mails, filiações e divisão real de tarefas com todos os autores.
- [ ] Conferir a declaração de uso de IA com a equipe e com a regra do enunciado.
- [ ] Ajustar as referências de Kafka e Elasticsearch às versões efetivamente utilizadas.
- [ ] Abrir os links das execuções citadas e conferir logs/artefatos.
- [ ] Conferir o PDF final página a página e manter o limite de 12 páginas.
- [ ] Não alterar métricas, resultados ou evidências sem nova comprovação.

---

**Escopo desta revisão:** sugestões editoriais e bibliográficas para avaliação dos autores. Este arquivo não substitui a revisão final do grupo, não altera o artigo e não encerra a issue principal #25.
