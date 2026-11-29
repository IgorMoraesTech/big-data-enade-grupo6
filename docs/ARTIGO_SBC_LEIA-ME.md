# Artigo TP2 no modelo SBC — versão de trabalho

**Arquivo principal:** artigo_sbc_tp2.tex.

## Finalidade e estado

Este artigo reúne resultados com evidência rastreável (Kafka/Elasticsearch, Redis, LDAP e busca com duas questões transcritas de 2023) e mantém explícitos os limites da avaliação.

O workflow `.github/workflows/sbc-article.yml` compila o artigo usando `docs/sbc-template.sty` versionado a partir do pacote SBC fornecido ao grupo, verifica o limite de 12 páginas e disponibiliza um **PDF de prévia** como artefato temporário do GitHub Actions. Isso elimina a dependência da disponibilidade de um download externo do estilo durante a compilação. Mesmo com sucesso na compilação, autores, resultados pendentes e apresentação gráfica continuam sujeitos à revisão.

**Não é a entrega final.** Não declarar o documento como PDF padrão SBC antes de compilar e revisar visualmente com o estilo SBC, revisar o conteúdo e conferir a paginação.

## Como gerar o PDF

1. Utilizar o arquivo `docs/sbc-template.sty` incluído no repositório, baseado no pacote SBC fornecido ao grupo. **Não substituir o artigo** pelo exemplo `sbc-template.tex` do pacote.
2. Manter o estilo no mesmo diretório de `artigo_sbc_tp2.tex`. O compilador utiliza essa cópia local, sem baixar dependência do modelo em runtime.
3. Compilar duas vezes para atualizar as referências:

```bash
cd docs
pdflatex -interaction=nonstopmode -halt-on-error artigo_sbc_tp2.tex
pdflatex -interaction=nonstopmode -halt-on-error artigo_sbc_tp2.tex
pdfinfo artigo_sbc_tp2.pdf | grep Pages
```

4. Conferir o PDF visualmente, incluindo tabelas, hyperlinks e limite de **12 páginas**.

## Checklist de revisão antes da submissão

- [ ] Completar nomes e contatos **reais** dos integrantes.
- [ ] Conferir a divisão das tarefas com os autores (não inferir contribuição de todos a partir de commits).
- [ ] Confirmar a rubrica, limite de páginas e regra de declaração de IA fornecidos pelo professor.
- [ ] Verificar referências bibliográficas, títulos, versões, datas de acesso e URLs.
- [x] PRs #52, #72 e #77 integradas: artigo distingue oito documentos catalogados, 80 registros estruturados e auditoria com PDFs oficiais, sem afirmar cobertura completa do ENADE.
- [x] PR #78 do Álvaro integrada: 50 questões objetivas revisadas segundo a planilha humana declarada, 25 por curso, com 44/50 (88%) integralmente corretas nos seis campos. Resultados e limitações incorporados ao artigo pela PR #77.
- [ ] Conferir latências, unidades e metodologia nos respectivos logs do GitHub Actions.
- [ ] Manter a ressalva de que o benchmark de cache alterou o termo das consultas entre cenários.
- [ ] Manter Kerberos e segurança de produção explicitamente não implementados.
- [ ] Compilar o arquivo com o estilo oficial SBC e revisar página a página antes da entrega.
- [ ] Fechar issue #25 somente depois da versão final ser submetida.

## Fontes das medições

- Busca interdisciplinar com duas questões transcritas: https://github.com/IgorMoraesTech/big-data-enade-grupo6/actions/runs/46114404693
- Cache e latências (30 consultas por cenário): https://github.com/IgorMoraesTech/big-data-enade-grupo6/actions/runs/46202793628
- Consumer lag 80→0, 80 documentos sintéticos em 6,983 segundos (11,456 docs/s): https://github.com/IgorMoraesTech/big-data-enade-grupo6/actions/runs/46202793628

**O material é um rascunho de editoração e não comprova conclusão das entregas finais.**

**Última prévia técnica:** [PR #77](https://github.com/IgorMoraesTech/big-data-enade-grupo6/pull/77), [compilação SBC aprovada](https://github.com/IgorMoraesTech/big-data-enade-grupo6/actions/runs/46223782342), **7 páginas A4**, com revisão visual da prévia. Ainda não é prova de PDF final entregue ou submetido. Afiliações, contatos, divisão real de tarefas, revisão editorial #59, referências e declaração de IA continuam exigindo confirmação final.
