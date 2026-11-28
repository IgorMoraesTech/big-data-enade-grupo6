import argparse
import bisect
import hashlib
import json
import re
from pathlib import Path

import fitz
from app.schema import Question, stable_question_id

QUESTION_PATTERN = re.compile(
    r"(?im)^[ \t]*QUEST[ÃA]O[ \t]+(?:(DISCURSIVA)[ \t]+)?0?(\d{1,3})\b"
)
SURVEY_PATTERN = re.compile(
    r"(?im)^[ \t]*QUESTION[ÁA]RIO[ \t]+(?:DE[ \t]+PERCEP[ÇC][ÃA]O|DO[ \t]+ESTUDANTE)\b"
)
ALTERNATIVE_LINE = re.compile(r"^[ \t]*([A-E])(?:[).]|[ \t]+)(.*)$")
LETTER_ONLY_LINE = re.compile(r"^[ \t]*([A-E])[ \t]*$")
PROMPT_PATTERN = re.compile(
    r"(?im)^[ \t]*(?:A partir\b|Com base\b|Considerando\b|Tendo em vista\b|"
    r"À luz\b|De acordo\b|A respeito\b|Acerca\s+(?:de|do|da|dos|das)\b|"
    r"Em relação\b|Com relação\b|Analise\b|Explique\b|Indique\b|"
    r"Apresente\b|Faça o que se pede\b|Assinale\b|É correto\b|E correto\b|"
    r"O que se afirma\b|Qual\b|Quais\b|Sobre\b|"
    r"No que se refere\b|A alternativa\b|No caso\b|"
    r"A esse respeito\b|Em face\b|Com referência\b)"
)
ASSERTION_PATTERN = re.compile(r"(?im)^[ \t]*I[.)][ \t]+")
WATERMARK_PATTERN = re.compile(r"VALIDIN[ E3]P\d*", re.IGNORECASE)


class ExtractionError(ValueError):
    pass


def clean_question_text(value: str) -> str:
    value = value.split("RASCUNHO", 1)[0]
    value = WATERMARK_PATTERN.sub("", value)
    value = re.sub(r"(?im)^[ \t]*\*[Rr]\d{7,}\*[ \t]*$", "", value)
    value = re.sub(r"(?im)^[ \t]*(?:Enfermagem|Fisioterapia)(?:[ \t]+\d+)?[ \t]*$", "", value)
    value = re.sub(r"(?im)^[ \t]*(?:FORMA[ÇC][ÃA]O[ \t]+GERAL|COMPONENTE[ \t]+ESPEC[IÍ]FICO)[ \t]*$", "", value)
    value = re.sub(r"(?im)^[ \t]*\d+[ \t]+(?:Enfermagem|Fisioterapia)[ \t]*$", "", value)
    value = re.sub(r"\n{3,}", "\n\n", value)
    return value.strip()


def split_context_and_statement(block: str) -> tuple[str | None, str]:
    block = clean_question_text(block)
    candidates = [match.start() for match in PROMPT_PATTERN.finditer(block)]
    if re.search(r"(?im)^\s*TEXTO\s+\d+\b", block):
        candidates.extend(match.start() for match in ASSERTION_PATTERN.finditer(block))
    if not candidates:
        return None, block
    boundary = min(candidates)
    context = block[:boundary].strip()
    statement = block[boundary:].strip()
    if not context or not statement:
        return None, block
    return context, statement


def split_alternatives(block: str) -> tuple[str, dict[str, str]]:
    lines = block.splitlines()
    markers = []
    for index, line in enumerate(lines):
        match = ALTERNATIVE_LINE.match(line)
        if match:
            markers.append((index, match.group(1), match.group(2).strip()))
        else:
            match = LETTER_ONLY_LINE.match(line)
            if match:
                markers.append((index, match.group(1), ""))
    for start in range(len(markers)):
        sequence = markers[start:start + 5]
        if len(sequence) < 5 or [entry[1] for entry in sequence] != list("ABCDE"):
            continue
        answers = {}
        for i, (line_index, letter, first) in enumerate(sequence):
            next_line = sequence[i + 1][0] if i < 4 else len(lines)
            answer = "\n".join(([first] if first else []) + lines[line_index + 1:next_line]).strip()
            if not answer:
                break
            answers[letter] = answer
        statement = "\n".join(lines[:sequence[0][0]]).strip()
        if len(answers) == 5 and statement:
            return statement, answers
    return block.strip(), {}


def _page_text(page: fitz.Page) -> str:
    blocks = []
    for block in page.get_text("blocks"):
        if len(block) < 5 or not block[4].strip():
            continue
        footer_text = block[4].strip()
        if block[1] >= page.rect.height - 35 and re.fullmatch(
            r"(?is)(?:(?:Enfermagem|Fisioterapia)\s*)?\d{1,3}\s*(?:(?:Enfermagem|Fisioterapia)\s*)?",
            footer_text,
        ):
            continue
        blocks.append(block)
    split = None
    candidates = []
    for left in blocks:
        for right in blocks:
            if right[0] - left[0] < page.rect.width * 0.25:
                continue
            vertical_overlap = min(left[3], right[3]) - max(left[1], right[1])
            if vertical_overlap >= 8:
                candidates.append((right[0] - left[0], left[0], right[0]))
    if candidates:
        _, left_x, right_x = max(candidates)
        split = (left_x + right_x) / 2
    if split is None:
        return page.get_text(sort=True)
    ordered = sorted(
        blocks,
        key=lambda block: (0 if block[0] < split else 1, block[1], block[0]),
    )
    return "\n".join(block[4].strip() for block in ordered)


def _page_index(position: int, offsets: list[int]) -> int:
    return max(0, bisect.bisect_right(offsets, position) - 1)


def _source_pages(start: int, end: int, text: str,
                  pages: list[tuple[int, str]], offsets: list[int]) -> list[int]:
    first_index = _page_index(start, offsets)
    result = []
    for index, (page_number, page_text) in enumerate(pages):
        page_start = offsets[index]
        page_end = page_start + len(page_text)
        overlap_start = max(start, page_start)
        overlap_end = min(end, page_end)
        if overlap_start >= overlap_end:
            continue
        segment = clean_question_text(text[overlap_start:overlap_end])
        meaningful = re.sub(r"[^0-9A-Za-zÀ-ÿ]", "", segment)
        if index == first_index or len(meaningful) >= 5:
            result.append(page_number)
    return result or [pages[first_index][0]]


def _question_id(source_url: str, year: int, course: str, section: str,
                 number: int, question_type: str) -> str:
    base = stable_question_id(source_url, year, course, section, number)
    if question_type == "discursive":
        return hashlib.sha256(f"{base}|discursive".encode("utf-8")).hexdigest()
    return base


def _discursive_section(position: int, pages: list[tuple[int, str]],
                        offsets: list[int], fallback: str) -> str:
    index = _page_index(position, offsets)
    local_position = max(0, position - offsets[index])
    prefix = pages[index][1][:local_position]
    if re.search(r"COMPONENTE\s+ESPEC[IÍ]FICO", prefix, re.IGNORECASE):
        return "CE"
    if re.search(r"FORMA[ÇC][ÃA]O\s+GERAL", prefix, re.IGNORECASE):
        return "FG"
    return fallback


def extract(pdf: str, source_url: str, year: int, course: str,
            area: str, section: str = "auto", strict: bool = False) -> list[Question]:
    if section not in ("auto", "FG", "CE"):
        raise ValueError("Seção deve ser auto, FG ou CE")
    pages = []
    with fitz.open(pdf) as doc:
        for index, page in enumerate(doc):
            pages.append((index + 1, _page_text(page)))
    if not pages:
        return []

    offsets = []
    length = 0
    for _page, page_text in pages:
        offsets.append(length)
        length += len(page_text) + 1
    text = "\n".join(page_text for _page, page_text in pages)
    survey = SURVEY_PATTERN.search(text)
    if survey:
        text = text[:survey.start()]

    matches = list(QUESTION_PATTERN.finditer(text))
    results = []
    discursive_count = 0
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        block = clean_question_text(text[match.end():end])
        number = int(match.group(2))
        is_discursive = bool(match.group(1))
        source_pages = _source_pages(match.start(), end, text, pages, offsets)

        if is_discursive:
            discursive_count += 1
            fallback = "FG" if discursive_count == 1 else "CE"
            question_section = _discursive_section(match.start(), pages, offsets, fallback)
            context, statement = split_context_and_statement(block)
            if not statement:
                if strict:
                    raise ExtractionError(f"Questão discursiva {number} sem enunciado: {pdf}")
                continue
            results.append(Question(
                id=_question_id(source_url, year, course, question_section, number, "discursive"),
                year=year, area=area, course=course, section=question_section, number=number,
                question_type="discursive", statement=statement, context=context,
                alternatives={}, answer=None, annulled=False,
                competencies=[], knowledge_objects=[], source_pdf=source_url,
                source_pages=source_pages,
            ))
            continue

        if not 1 <= number <= 38:
            continue
        statement_block, alternatives = split_alternatives(block)
        if len(alternatives) != 5:
            if strict:
                raise ExtractionError(
                    f"Questão objetiva {number} sem alternativas A-E completas em {pdf} "
                    f"(páginas {source_pages})"
                )
            continue
        question_section = ("FG" if number <= 9 else "CE") if section == "auto" else section
        context, statement = split_context_and_statement(statement_block)
        results.append(Question(
            id=_question_id(source_url, year, course, question_section, number, "objective"),
            year=year, area=area, course=course, section=question_section, number=number,
            question_type="objective", statement=statement, context=context,
            alternatives=alternatives, answer=None, annulled=False,
            competencies=[], knowledge_objects=[], source_pdf=source_url,
            source_pages=source_pages,
        ))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", required=True)
    parser.add_argument("--year", required=True, type=int)
    parser.add_argument("--course", required=True)
    parser.add_argument("--area", required=True)
    parser.add_argument("--section", default="auto", choices=["auto", "FG", "CE"])
    parser.add_argument("--source-url", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    questions = extract(
        args.pdf, args.source_url, args.year, args.course, args.area,
        args.section, strict=args.strict,
    )
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    temporary = out.with_suffix(out.suffix + ".tmp")
    temporary.write_text(
        "".join(json.dumps(q.model_dump(), ensure_ascii=False) + "\n" for q in questions),
        encoding="utf-8",
    )
    temporary.replace(out)
    print(f"Extraídos {len(questions)} candidatos; revisão manual obrigatória: {out}")


if __name__ == "__main__":
    main()
