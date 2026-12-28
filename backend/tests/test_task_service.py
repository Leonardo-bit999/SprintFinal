from datetime import datetime, timezone

from app.services.task_service import (
    build_task_candidates,
    parse_due_date,
    task_identity,
)


def test_datas_explicitas_viram_datetime():
    esperado = datetime(2027, 1, 10, 12, 0, tzinfo=timezone.utc)
    for texto in ("10/01/2027", "10-01-2027", "2027-01-10", "10 de janeiro de 2027"):
        assert parse_due_date(texto) == esperado, texto


def test_mes_com_acento_e_ordinal():
    assert parse_due_date("15 de março de 2027").month == 3
    assert parse_due_date("1º de março de 2027").day == 1


def test_datas_ambiguas_nao_sao_adivinhadas():
    for texto in (None, "", "como no edital", "10 de janeiro", "de 10 a 15/01/2027", "31/02/2027"):
        assert parse_due_date(texto) is None, texto


def test_identidade_ignora_caixa_e_espacos():
    a = task_identity("Pagar  Taxa", None, 3)
    b = task_identity("pagar taxa", None, 3)
    assert a == b
    assert a != task_identity("pagar taxa", None, 4)


def test_candidatos_a_partir_da_analise():
    dados = {
        "required_documents": [
            {"description": "RG e CPF", "category": "documento", "source_page": 4}
        ],
        "important_dates": [
            {"event": "Fim das inscrições", "date": "10/01/2027", "source_page": 2}
        ],
    }
    candidatos = build_task_candidates(dados)
    titulos = [c["title"] for c in candidatos]
    assert any("RG e CPF" in t for t in titulos)
    com_data = [c for c in candidatos if c["due_date"] is not None]
    assert com_data and com_data[0]["source_page"] == 2
