import fitz

from scripts.extract_pdf import extract


def _add_page(doc, text):
    page = doc.new_page()
    page.insert_text((50, 60), text)


def test_extracts_objective_and_discursive_with_context_and_physical_pages(tmp_path):
    doc = fitz.open()
    _add_page(
        doc,
        "FORMAÇÃO GERAL\nQUESTÃO DISCURSIVA 01\n"
        "Texto-base da questão discursiva.\n"
        "A partir das ideias apresentadas, explique a situação.",
    )
    _add_page(
        doc,
        "QUESTÃO 01\nTexto-base da objetiva.\n"
        "Considerando o texto, assinale a opção correta.\n"
        "A alternativa A\nB alternativa B\nC alternativa C\n"
        "D alternativa D\nE alternativa E",
    )
    _add_page(
        doc,
        "COMPONENTE ESPECÍFICO\nQUESTÃO DISCURSIVA 02\n"
        "TEXTO 1\nContexto clínico apresentado.\n"
        "Com base no caso clínico, indique uma conduta.",
    )
    _add_page(
        doc,
        "QUESTÃO 10\nEnunciado da questão específica.\n"
        "A opção A\nB opção B\nC opção C\nD opção D\nE opção E",
    )
    pdf = tmp_path / "mixed.pdf"
    doc.save(pdf)
    doc.close()

    questions = extract(
        str(pdf), "https://example.invalid/prova.pdf", 2023,
        "Curso de teste", "Área de teste", strict=True,
    )

    assert [(q.number, q.section, q.question_type) for q in questions] == [
        (1, "FG", "discursive"),
        (1, "FG", "objective"),
        (2, "CE", "discursive"),
        (10, "CE", "objective"),
    ]
    assert questions[0].context == "Texto-base da questão discursiva."
    assert "A partir das ideias" in questions[0].statement
    assert questions[0].source_pages == [1]
    assert questions[1].context == "Texto-base da objetiva."
    assert questions[1].alternatives["E"] == "alternativa E"
    assert questions[1].source_pages == [2]
    assert questions[2].context == "TEXTO 1\nContexto clínico apresentado."
    assert "indique uma conduta" in questions[2].statement
    assert questions[2].source_pages == [3]
    assert questions[3].source_pages == [4]
    assert len({question.id for question in questions}) == 4


def test_objective_question_keeps_pages_when_alternatives_continue(tmp_path):
    doc = fitz.open()
    _add_page(
        doc,
        "QUESTÃO 04\nEnunciado que continua na próxima página.\n"
        "A alternativa A\nB alternativa B\nC alternativa C",
    )
    _add_page(
        doc,
        "D alternativa D\nE alternativa E\n"
        "QUESTÃO 05\nOutra questão.\n"
        "A opção A\nB opção B\nC opção C\nD opção D\nE opção E",
    )
    pdf = tmp_path / "multipage.pdf"
    doc.save(pdf)
    doc.close()

    questions = extract(
        str(pdf), "https://example.invalid/multipage.pdf", 2023,
        "Curso de teste", "Área de teste", strict=True,
    )

    assert questions[0].number == 4
    assert questions[0].source_pages == [1, 2]
    assert questions[0].alternatives["E"] == "alternativa E"
    assert questions[1].number == 5
    assert questions[1].source_pages == [2]
