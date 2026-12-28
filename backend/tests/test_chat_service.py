"""A garantia central do chat: o modelo só escolhe números de fonte,
e o código monta página e trecho a partir dos dados reais."""

from types import SimpleNamespace

from app.schemas.chat import ChatCitation, ChatGenerationResult
from app.services import chat_service

CHUNKS = [
    {"chunk_id": "c1", "page_start": 3, "page_end": 3, "content": "Taxa de R$ 100."},
    {"chunk_id": "c2", "page_start": 7, "page_end": 7, "content": "Prova em 20/02."},
]


def cliente_falso(resultado: ChatGenerationResult):
    modelos = SimpleNamespace(
        generate_content=lambda **_: SimpleNamespace(parsed=resultado, text=None)
    )
    return SimpleNamespace(models=modelos)


def test_sem_trechos_nao_chama_o_modelo():
    resposta = chat_service.generate_chat_answer("Qual a taxa?", [])
    assert resposta["insufficient_context"] is True
    assert resposta["sources"] == []


def test_fontes_vem_dos_trechos_reais(monkeypatch):
    resultado = ChatGenerationResult(
        answer="A taxa é R$ 100.",
        citations=[ChatCitation(source_number=1)],
    )
    monkeypatch.setattr(chat_service, "get_chat_client", lambda: cliente_falso(resultado))

    resposta = chat_service.generate_chat_answer("Qual a taxa?", CHUNKS)

    assert resposta["sources"] == [
        {"chunk_id": "c1", "page_start": 3, "page_end": 3, "excerpt": "Taxa de R$ 100."}
    ]


def test_fontes_inventadas_sao_descartadas(monkeypatch):
    resultado = ChatGenerationResult(
        answer="Resposta.",
        citations=[
            ChatCitation(source_number=99),
            ChatCitation(source_number=0),
            ChatCitation(source_number=-1),
            ChatCitation(source_number=2),
            ChatCitation(source_number=2),
        ],
    )
    monkeypatch.setattr(chat_service, "get_chat_client", lambda: cliente_falso(resultado))

    resposta = chat_service.generate_chat_answer("Quando é a prova?", CHUNKS)

    assert [s["chunk_id"] for s in resposta["sources"]] == ["c2"]


def test_pergunta_vazia_e_recusada():
    import pytest

    with pytest.raises(chat_service.ChatServiceError):
        chat_service.generate_chat_answer("   ", CHUNKS)
