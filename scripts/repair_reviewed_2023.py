"""Corrige cinco discrepâncias específicas reportadas na revisão humana de 50 questões.

Não normaliza arbitrariamente PDFs nem substitui revisão humana; cada correção
é identificada por prova oficial, questão, página, padrão de fechamento e
rótulos espúrios comprovados em evidence/validation_50_reviewed.csv.
"""
from __future__ import annotations

import argparse
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

from app.schema import Question
from scripts.apply_curated_visual import OPTION_E_END

ROOT = Path(__file__).resolve().parents[1]
PROOFS = {
    "Enfermagem": "https://riep.inep.gov.br/bitstreams/c54c9655-3ffe-4b4d-a5cc-dc02785b7af5/download",
    "Fisioterapia": "https://riep.inep.gov.br/bitstreams/b1b9d85b-a2b4-4d2d-bc8b-22db3713767b/download",
}


@dataclass(frozen=True)
class Repair:
    course: str
    number: int
    page: int
    end: re.Pattern
    tail_marker: re.Pattern
    restore_assertion_connector: bool = False


REPAIRS = (
    Repair("Enfermagem", 1, 3,
           re.compile(r"proposi[çc][õo]es\s+falsas\s*\.", re.I),
           re.compile(r"foto\s*:\s*FAO.{0,320}\bPORQUE\b", re.I | re.S),
           True),
    Repair("Fisioterapia", 1, 3,
           re.compile(r"proposi[çc][õo]es\s+falsas\s*\.", re.I),
           re.compile(r"foto\s*:\s*FAO.{0,320}\bPORQUE\b", re.I | re.S),
           True),
    Repair("Fisioterapia", 3, 5,
           OPTION_E_END,
           re.compile(r"meta\s+de\s+vacina|imunizante|BCG|tr[íi]plice", re.I)),
    Repair("Enfermagem", 35, 36,
           re.compile(r"a\s+ser\s+realizada\s+ap[óo]s\s+15\s+dias\s*\.", re.I),
           re.compile(r"ACOMPANHANDO\s+O\s+CRESCIMENTO|World\s+Health\s+Organization", re.I)),
    Repair("Fisioterapia", 27, 28,
           re.compile(r"II\s+e\s+III\s*\.", re.I),
           re.compile(r"M[úu]sculo\s+denervado|Milissegundos|Dura[çc][ãa]o\s+do\s+pulso", re.I)),
)

FAO_CAPTION = (
    "Foto: FAO/Anatolii Stepanov. Colheita de trigo perto da vila de Krasne, "
    "na Ucrânia."
)


def _target(question: Question, repair: Repair) -> bool:
    return (question.year == 2023 and question.course == repair.course
            and question.section == ("FG" if repair.number < 10 else "CE")
            and question.question_type == "objective"
            and question.number == repair.number
            and question.source_pdf == PROOFS[repair.course])


def _patch(question: Question, repair: Repair) -> Question:
    if repair.page not in question.source_pages:
        raise ValueError(f"Página divergente de {repair.course} questão {repair.number}")
    original_e = question.alternatives.get("E", "")
    matches = list(repair.end.finditer(original_e))
    if not matches:
        raise ValueError(
            f"Final da alternativa E divergente: {repair.course} questão {repair.number}; "
            f"sufixo={original_e[-120:]!r}"
        )
    end = matches[-1].end()
    tail = original_e[end:].strip()
    if tail and not repair.tail_marker.search(tail):
        raise ValueError(
            f"Cauda de alternativa E não corresponde à revisão: "
            f"{repair.course} questão {repair.number}; sufixo={tail[-120:]!r}"
        )
    if tail and len(tail) > 2500:
        raise ValueError("Cauda excessivamente longa; revisar manualmente")
    statement = question.statement
    context = (question.context or "").strip()
    if repair.restore_assertion_connector:
        if tail and not re.search(r"\bPORQUE\b", tail, re.I):
            raise ValueError("Conector PORQUE não está no trecho espúrio")
        if not re.search(r"\bPORQUE\b", statement, re.I):
            # A revisão documentou PORQUE entre I e II, não como parte da alternativa E.
            marker = re.compile(r"(?m)^(?=\s*II\s*[.)]\s+)")
            if not marker.search(statement):
                raise ValueError("Afirmação II não encontrada para repor PORQUE")
            statement = marker.sub("PORQUE\n", statement, count=1)
        if "FAO/Anatolii Stepanov" not in context:
            context = (context + "\n\n" if context else "") + (
                "Legenda da fotografia da prova oficial: " + FAO_CAPTION
            )
    else:
        visual_note = (
            f"**Gráfico original não integralmente convertido:** consultar a "
            f"[página {repair.page} da prova oficial]"
            f"({question.source_pdf}#page={repair.page}) para interpretar a imagem."
        )
        if visual_note not in context:
            context = (context + "\n\n" if context else "") + visual_note
    alternatives = dict(question.alternatives)
    alternatives["E"] = original_e[:end].strip()
    return Question.model_validate(question.model_copy(update={
        "statement": statement, "context": context, "alternatives": alternatives,
    }).model_dump())


def apply(questions: list[Question]) -> tuple[list[Question], dict]:
    updated = list(questions)
    details = []
    for repair in REPAIRS:
        found = [i for i, q in enumerate(updated) if _target(q, repair)]
        if len(found) != 1:
            raise ValueError(
                f"Exige exatamente uma questão por regra: {repair.course} "
                f"{repair.number}; encontrados={len(found)}"
            )
        index = found[0]
        original = updated[index]
        transformed = _patch(original, repair)
        updated[index] = transformed
        details.append({
            "curso": repair.course, "questao": repair.number,
            "pagina": repair.page, "alterado": transformed != original,
            "restaurou_conector": repair.restore_assertion_connector,
        })
    if len(updated) != len(questions):
        raise ValueError("Número de questões mudou")
    return updated, {
        "status": "cinco_casos_revistos_aplicados_sem_generalizar",
        "alvos": details,
        "questoes_modificadas": sum(item["alterado"] for item in details),
        "total_preservado": len(updated),
        "limites": (
            "Correções pontuais apoiadas pela revisão declarada das 50 questões. "
            "O histórico 44/50 não foi recalculado; figuras não são reconstruídas."
        ),
    }


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args(argv)
    if args.output.resolve() == args.input.resolve() or (
        args.report and args.report.resolve() in {
            args.input.resolve(), args.output.resolve()
        }
    ):
        parser.error("Não sobrescrever entrada nem relatório")
    original = [
        Question.model_validate_json(line)
        for line in args.input.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    updated, report = apply(original)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temp = args.output.with_name(args.output.name + ".tmp")
    try:
        temp.write_text("".join(
            json.dumps(q.model_dump(mode="json"), ensure_ascii=False) + "\n"
            for q in updated
        ), encoding="utf-8")
        os.replace(temp, args.output)
    finally:
        temp.unlink(missing_ok=True)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        temp_report = args.report.with_name(args.report.name + ".tmp")
        try:
            temp_report.write_text(
                json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            os.replace(temp_report, args.report)
        finally:
            temp_report.unlink(missing_ok=True)
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
