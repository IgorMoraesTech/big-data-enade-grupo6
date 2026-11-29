# TP2-27 — controle de fechamento e submissão do Grupo 6

**Status: NÃO SUBMETIDO.** Não preencher link inexistente nem marcar itens como concluídos antes da verificação. Prazo de referência do enunciado: **29/11/2026, 23h59 (horário local da disciplina)**; não presumir prorrogação sem confirmação formal.

## Entregáveis confirmados até 28–29/11

| Entregável | Evidência já disponível | Pendência indispensável |
|---|---|---|
| Repositório GitHub | Código, Compose, README, testes, workflows e histórico de PRs na branch main | Conferir acesso para professor e que nenhum segredo foi publicado |
| Relatório SBC | docs/artigo_sbc_tp2.tex compila em **6 páginas A4** no GitHub Actions; modelo local SBC, cinco nomes preenchidos | Confirmar filiação/e-mails; atribuições reais; revisão da Sharon (#59); integrar dados da auditoria de 50 questões somente se existirem (#23); revisar PDF definitivo |
| Vídeo (até 5 min) | Roteiro docs/ROTEIRO_VIDEO_TP2.md | **Gravar, publicar e verificar link**: não existe vídeo pronto comprovado |
| Execução do pipeline | Docker E2E, testes Python/Chromium, autenticação LDAP e recuperação Kafka aprovados | Apresentar somente comportamento observado e anexar referências corretas |
| Cobertura ENADE | 8 PDFs catalogados de Enfermagem/Fisioterapia 2023; extração em lote documentou 80 registros estruturados, 76 objetivas + 4 discursivas | Não afirmar cobertura integral nem 50 questões auditadas; validação manual #23 pendente |
| Kerberos e conteúdo visual | Opções de cliente Kafka GSSAPI e inventário de mídia candidatos disponíveis | KDC/handshake Kerberos **não demonstrados**; conversões multimídia complexas **não verificadas**; declarar no relatório |

## Checklist obrigatório para fechar a entrega

- [ ] **GitHub:** branch main com os merges aprovados, README verificável e acesso por conta sem privilégios administrativos.
- [ ] **Segurança:** nenhuma keytab, senha privada, arquivo .env ou token em commits, anexos ou gravação. Credenciais demonstrativas apenas em laboratório isolado.
- [ ] **Relatório:** editar docs/artigo_sbc_tp2.tex com atribuições reais e dados acadêmicos confirmados; compilar via workflow Compilar artigo SBC; conferir **até 12 páginas**, texto, fontes, figuras, legibilidade e bibliografia. Baixar PDF definitivo do artefato do workflow.
- [ ] **Revisão:** considerar arquivo separado docs/revisao_relatorio.md da Sharon (#59), quando submetido, sem inventar referências.
- [ ] **Extração:** caso o Álvaro entregue dados da #23, conferir no CSV amostra de 50, páginas, auditoria humana, taxa e classificação de erros; adicionar ao relatório somente estatísticas calculadas a partir dessas revisões. Sem arquivo validado, declarar pendência.
- [ ] **Vídeo:** capturar execução real, até **5min**, áudio compreensível, mostrar busca intercurso, cache/carrinho, LDAP HTTP 403 e evidências; publicar e testar acesso em janela anônima.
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
2. 80 registros obtidos pelo extrator não equivalem a 80 revisões humanas. A issue #23 exige **50 questões auditadas manualmente**.
3. Figuras complexas e fórmulas de imagens são candidatos para revisão, não conversões automáticas validadas.
4. Clientes Kafka possuem configuração SASL/GSSAPI, **mas KDC e Kerberos operacional entre serviços não foram implementados**. LDAP em rede de laboratório sem TLS não é segurança de produção.
5. Métricas de latência e docs/s vêm de testes sintéticos e cenários controlados, não de medição distribuída em produção.

**Instrução de coordenação:** não esperar o fechamento de todas as issues para preparar a gravação e a submissão. Relatar limites com transparência, mas reservar tempo suficiente para publicar o vídeo e enviar os materiais dentro do prazo.
