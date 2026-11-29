# TP2-27 — controle de fechamento e submissão do Grupo 6

**Status: NÃO SUBMETIDO.** Não preencher link inexistente nem marcar itens como concluídos antes da verificação. Prazo de referência do enunciado: **29/11/2026, 23h59 (horário local da disciplina)**; não presumir prorrogação sem confirmação formal.

## Estado técnico da entrega — 29/11/2026

| Entregável | Evidência já disponível | Pendência indispensável |
|---|---|---|
| Repositório GitHub | Código, Compose, README, testes, workflows e histórico de PRs na branch main | Conferir acesso para professor e que nenhum segredo foi publicado |
| Relatório SBC | docs/artigo_sbc_tp2.tex compila em **7 páginas A4** com modelo local SBC; cinco autores listados; PR #77, CI LaTeX [#46223782342](https://github.com/IgorMoraesTech/big-data-enade-grupo6/actions/runs/46223782342) aprovado; PDF prévio inspecionado visualmente | Confirmar filiação/e-mails, atribuições reais, uso de IA e referências; avaliar a revisão da Sharon (#59); conferir e disponibilizar PDF definitivo |
| Vídeo (até 5 min) | Pendente de comprovação | **Gravar, publicar e verificar link**: não existe vídeo pronto comprovado |
| Execução do pipeline | Docker E2E, testes Python/Chromium, autenticação LDAP e recuperação Kafka aprovados; [auditoria PDF oficial #46230315970](https://github.com/IgorMoraesTech/big-data-enade-grupo6/actions/runs/46230315970) verificou 80 itens, 76 gabaritos, um gráfico transcrito e cinco reparos pontuais | Apresentar somente comportamento observado e anexar referências corretas; a revisão manual original continua 44/50 (88%) |
| Cobertura ENADE | 8 PDFs catalogados de Enfermagem/Fisioterapia 2023; extração em lote documentou 80 registros estruturados, 76 objetivas + 4 discursivas | Não afirmar cobertura integral; revisão humana declarada de 50 questões objetivas documentada na PR #78, com 44/50 (88%) registros integralmente corretos na amostra |
| Kerberos e conteúdo visual | Laboratório Kafka/KDC **real** testado por GSSAPI na [Actions #46230809262](https://github.com/IgorMoraesTech/big-data-enade-grupo6/actions/runs/46230809262); gráfico Enfermagem FG-03 convertido em tabela manual, e cinco reparos de extração adicionais testados em fontes oficiais | **RF22 permanece parcial:** falta autenticação Kerberos/TLS entre todos os serviços do pipeline principal; RF04 também parcial, sem conversão geral de fórmulas e diagramas |

## Checklist obrigatório para fechar a entrega

- [ ] **GitHub:** branch main com os merges aprovados, README verificável e acesso por conta sem privilégios administrativos.
- [ ] **Segurança:** nenhuma keytab, senha privada, arquivo .env ou token em commits, anexos ou gravação. Credenciais demonstrativas apenas em laboratório isolado.
- [ ] **Relatório:** editar docs/artigo_sbc_tp2.tex com atribuições reais e dados acadêmicos confirmados; compilar via workflow Compilar artigo SBC; conferir **até 12 páginas**, texto, fontes, figuras, legibilidade e bibliografia. Baixar PDF definitivo do artefato do workflow.
- [ ] **Revisão:** considerar arquivo separado docs/revisao_relatorio.md da Sharon (#59), quando submetido, sem inventar referências.
- [x] **Extração — amostra:** PR #78 do Álvaro integrada e issue #23 concluída; CSV com 50 revisões declaradas (25 de cada curso), cálculos conferidos e resultados integrados ao artigo pela PR #77. A validação aritmética não equivale a segunda inspeção visual independente, e os resultados não se estendem a discursivas, gabaritos e mídias.
- [ ] **Vídeo:** confirmar que o link entregue é acessível e que a demonstração não ultrapassa **5 minutos**, conforme enunciado.
- [ ] **Links:** confirmar URL do GitHub e da versão final do PDF e do vídeo; não usar links de prévia temporária do GitHub Actions como entrega definitiva sem verificar expiração.
- [ ] **Submissão:** um integrante abrir a plataforma da disciplina, anexar/colar os três entregáveis requeridos e verificar recibo/tela de confirmação **antes do prazo**.
- [ ] **Confirmação:** registrar data e hora real, plataforma, integrante responsável e evidência de recebimento abaixo. Só então fechar a issue #27.

## Links e campos para completar somente com evidência real

- Código: https://github.com/IgorMoraesTech/big-data-enade-grupo6
- Artigo LaTeX: https://github.com/IgorMoraesTech/big-data-enade-grupo6/blob/main/docs/artigo_sbc_tp2.tex
- Histórico de compilação SBC: https://github.com/IgorMoraesTech/big-data-enade-grupo6/actions/workflows/sbc-article.yml
- **PDF final do relatório:** PENDENTE — publicar artefato definitivo e confirmar link e disponibilidade.
- **Link do vídeo (até 5 min):** PENDENTE — gravação e publicação por integrante.
- **Link/identificador da submissão na disciplina:** PENDENTE.
- **Data/hora de envio e recibo:** PENDENTE.
- **Responsável pelo envio:** PENDENTE de confirmação entre os integrantes.
- **Divisão individual de tarefas:** PENDENTE de confirmação; não atribuir trabalho de colegas sem consultar evidências reais.

## Principais limitações que devem constar no relatório

1. Dados oficiais catalogados: dois cursos de 2023, não coleção integral do ENADE.
2. 80 registros estruturados não são 80 revisões humanas. A amostra registrada pelo Álvaro contempla 50 questões objetivas (25 por curso); 44/50 foram marcadas integralmente corretas, sem avaliação de gabaritos, discursivas ou conteúdo visual.
3. Figuras complexas e fórmulas de imagens são candidatos para revisão, não conversões automáticas validadas.
4. Clientes Kafka possuem configuração SASL/GSSAPI, **mas KDC e Kerberos operacional entre serviços não foram implementados**. LDAP em rede de laboratório sem TLS não é segurança de produção.
5. Métricas de latência e docs/s vêm de testes sintéticos e cenários controlados, não de medição distribuída em produção.

**Nota de submissão:** conferir os entregáveis efetivamente exigidos, seus links e o comprovante de envio dentro do prazo.
