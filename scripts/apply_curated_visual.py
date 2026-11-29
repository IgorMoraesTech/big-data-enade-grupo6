"""Anexa uma transcrição visual MANUAL, aprovada e ligada ao PDF oficial.

Não é conversor geral de gráficos; nunca altera o extrator original ou gabaritos.
Só modifica a questão FG-03 de Enfermagem/2023 com prova local SHA-256 verificada.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

from app.schema import Question

ROOT = Path(__file__).resolve().parents[1]
CURATED = ROOT / "evidence" / "media_vacinacao_enfermagem_2023_q03.md"
EXPECTED_SHA256 = "41d267263ed395bda17ac07543fe54cb2a76dfbbdb3777f0da3d1a057176d0cc"
PROOF_URLS = {
    "https://riep.inep.gov.br/bitstreams/c54c9655-3ffe-4b4d-a5cc-dc02785b7af5/download",
    "https://download.inep.gov.br/enade/provas_e_gabaritos/2023_PV_enfermagem.pdf",
}
HEADING = "**Gráfico da questão 03"
OPTION_E_END = re.compile(\n    r"conforme\\s+indicado\\s+no\\s+gr[áa]\\s*f[íi]\\s*co\\s*\\.",\n    re.IGNORECASE,\n)
NOISE_MARKER = re.compile(
    r"meta\s+de\s+vacina|imunizante|BCG|tr[íi]plice|tetraviral|"
    r"poliomielite|febre\s+amarela|hepatite|(?:\d{2}[,.]\d{2})|(?:90|95)\s*%",
    re.IGNORECASE,
)


def is_target(question: Question) -> bool:
    return (
        question.year == 2023
        and question.course == "Enfermagem"
        and question.section == "FG"
        and question.question_type == "objective"
        and question.number == 3
        and question.source_pdf in PROOF_URLS
    )


def validate_markdown(content: str) -> None:
    if not content.startswith(HEADING):
        raise ValueError("Transcrição deve identificar explicitamente a questão 03")
    rows = [line for line in content.splitlines() if line.startswith("|")]
    if len(rows) != 9:
        raise ValueError("Tabela deve conter cabeçalho, separador e sete imunizantes")
    cells = [[cell.strip() for cell in row.strip("|").split("|")] for row in rows]
    if any(len(row) != 7 for row in cells):
        raise ValueError("Tabela deve ter imunizante, meta e cinco anos em todas as linhas")
    if cells[0] != ["Imunizante", "Meta", "2017", "2018", "2019", "2020", "2021"]:
        raise ValueError("Cabeçalho ou anos divergentes")
    if any(cell != "---" for cell in cells[1]):
        raise ValueError("Separador de tabela inválido")
    names = [row[0] for row in cells[2:]]
    if names != [
        "BCG", "Tríplice Viral D1", "Tríplice Viral D2",
        "Tetraviral (SRC+VZ)", "Poliomielite", "Febre Amarela", "Hepatite A",
    ]:
        raise ValueError("Imunizantes inesperados")
    for row in cells[2:]:
        if row[1] not in ("90%", "95%"):
            raise ValueError("Meta de vacinação inválida")
        if any(not re.fullmatch(r"\d{1,3},\d{2}", value) for value in row[2:]):
            raise ValueError("Valor da série temporal inválido")


def apply(questions: list[Question], markdown: str) -> tuple[list[Question], dict]:
    validate_markdown(markdown)
    transformed = []
    matched = 0
    tail_removed = False
    for question in questions:
        if not is_target(question):
            transformed.append(question)
            continue
        matched += 1
        if 5 not in question.source_pages:
            raise ValueError("Questão 03 sem página física 5")
        if question.answer not in (None, "B"):
            raise ValueError("Gabarito inconsistente com o documento definitivo de Enfermagem")
        original_e = question.alternatives.get("E", "")
        match = OPTION_E_END.search(original_e)
        if not match:
            raise ValueError(\n                "Alternativa E sem fechamento reconhecível; manter texto intacto. "\n                f"Sufixo para diagnóstico: {original_e[-100:]!r}"\n            )
        extra = original_e[match.end():].strip()
        if extra and not NOISE_MARKER.search(extra):
            raise ValueError("Texto após E não se parece com o gráfico: preservar até revisão")
        cleaned_e = original_e[:match.end()].strip()
        context = (question.context or "").strip()
        if HEADING not in context:
            context = (context + "\n\n" if context else "") + markdown.strip()
        alternatives = dict(question.alternatives)
        alternatives["E"] = cleaned_e
        transformed.append(Question.model_validate(question.model_copy(update={
            "context": context, "alternatives": alternatives,
        }).model_dump()))
        tail_removed = bool(extra)
    if matched != 1:
        raise ValueError(f"Exige exatamente uma questão-alvo válida: {matched}")
    return transformed, {
        "status": "transcricao_manual_local_aplicada",
        "curso": "Enfermagem", "ano": 2023, "secao": "FG",
        "questao": 3, "pagina_fisica": 5,
        "registros_atingidos": matched,
        "fragmento_grafico_removido_de_alternativa_e": tail_removed,
        "total_questoes_preservado": len(questions),
        "auditoria_visual": "somente o grafico da questao 03, pagina 5",
        "cobertura_de_outros_graficos": "nao_validada",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--pdf", required=True, type=Path)
    parser.add_argument("--markdown", type=Path, default=CURATED)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    sources = {args.input.resolve(), args.pdf.resolve(), args.markdown.resolve()}
    destinations = [args.output.resolve()]
    if args.report:
        destinations.append(args.report.resolve())
    if len(set(destinations)) != len(destinations) or any(p in sources for p in destinations):
        parser.error("Saídas devem ser distintas entre si e dos arquivos de entrada")
    digest = hashlib.sha256(args.pdf.read_bytes()).hexdigest()
    if digest != EXPECTED_SHA256:
        raise ValueError("PDF de Enfermagem diferente da fonte oficial revisada: SHA-256")
    questions = [
        Question.model_validate_json(line)
        for line in args.input.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    updated, report = apply(questions, args.markdown.read_text(encoding="utf-8"))
    report["pdf_sha256"] = digest
    report["arquivo_fonte"] = args.pdf.name
    serialized = "".join(
        json.dumps(q.model_dump(mode="json"), ensure_ascii=False) + "\n"
        for q in updated
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temp = args.output.with_name(args.output.name + ".tmp")
    try:
        temp.write_text(serialized, encoding="utf-8")
        temp.replace(args.output)
    finally:
        temp.unlink(missing_ok=True)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        report_tmp = args.report.with_name(args.report.name + ".tmp")
        try:
            report_tmp.write_text(
                json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            report_tmp.replace(args.report)
        finally:
            report_tmp.unlink(missing_ok=True)
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
