"""Preparação dos testes: banco SQLite em memória e IA simulada (nada de rede, nada de cota)."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

try:
    import pymupdf
except ImportError:  # pragma: no cover
    import fitz as pymupdf

from app.database import Base, get_db
from app.main import app
from backend.app.api.routes.documents import get_gerador
from app.services.extracao import ExtracaoEdital

PAGINAS_EXEMPLO = [
    ["EDITAL Nº 001/2026 - CONCURSO PÚBLICO MUNICIPAL",
     "1. DAS DISPOSIÇÕES PRELIMINARES",
     "O Município de Exemplo torna pública a abertura de inscrições para o cargo de Assistente",
     "Administrativo, conforme as regras deste edital."],
    ["2. DAS INSCRIÇÕES",
     "As inscrições ficam abertas de 05 de janeiro de 2026 até 15 de fevereiro de 2026, às 18h,",
     "exclusivamente pelo site da banca organizadora.",
     "A taxa de inscrição é de R$ 120,00 (cento e vinte reais). O pagamento deve ser feito até 18 de feverei-",
     "ro de 2026, por boleto bancário."],
    ["3. DOS DOCUMENTOS",
     "O candidato deverá apresentar documento de identidade com foto e comprovante de escolaridade",
     "no ato da posse. A falta de qualquer documento implica eliminação do candidato."],
    ["4. DAS PROVAS",
     "A prova objetiva será aplicada em 08 de março de 2026, às 9h, em local a ser divulgado.",
     "CONTEÚDO PROGRAMÁTICO",
     "Língua Portuguesa: interpretação de texto, ortografia e concordância.",
     "Matemática: porcentagem, regra de três e raciocínio lógico."],
]

# Resposta "do Gemini" usada nos testes: 1 trecho com hífen de fim de linha, 1 com página errada,
# 1 inventado e 1 sem data clara, para exercitar a verificação.
EXTRACAO_SIMULADA = {
    "titulo": "Edital nº 001/2026", "orgao": "Município de Exemplo",
    "resumo": "Concurso para Assistente Administrativo.", "data_prova": "2026-03-08",
    "prazos": [
        {"descricao": "Fim das inscrições", "data": "2026-02-15", "data_original": "15 de fevereiro de 2026",
         "pagina": 2, "trecho": "até 15 de fevereiro de 2026, às 18h"},
        {"descricao": "Pagamento da taxa", "data": "2026-02-18", "data_original": "18 de fevereiro de 2026",
         "pagina": 2, "trecho": "até 18 de fevereiro de 2026, por boleto bancário"},
        {"descricao": "Prova objetiva", "data": "2026-03-08", "data_original": "08 de março de 2026",
         "pagina": 3, "trecho": "A prova objetiva será aplicada em 08 de março de 2026"},
        {"descricao": "Resultado preliminar", "data": "2026-03-30", "data_original": "30 de março de 2026",
         "pagina": 4, "trecho": "O resultado preliminar será divulgado em 30 de março de 2026"},
        {"descricao": "Convocação", "data": None, "data_original": "a definir",
         "pagina": 4, "trecho": "em local a ser divulgado"},
    ],
    "requisitos": [],
    "documentos_exigidos": [{"descricao": "Identidade com foto", "pagina": 3,
                             "trecho": "documento de identidade com foto e comprovante de escolaridade"}],
    "taxas": [{"descricao": "Taxa R$ 120,00", "pagina": 2, "trecho": "A taxa de inscrição é de R$ 120,00"}],
    "pontos_atencao": [{"descricao": "Falta de documento elimina", "pagina": 3,
                        "trecho": "implica eliminação do candidato"}],
    "disciplinas": [
        {"nome": "Língua Portuguesa", "topicos": ["interpretação de texto", "ortografia", "concordância"],
         "quantidade_questoes": None, "peso": None, "pagina": 4},
        {"nome": "Matemática", "topicos": ["porcentagem", "regra de três"],
         "quantidade_questoes": None, "peso": None, "pagina": 4},
    ],
}


def gerar_pdf(paginas=PAGINAS_EXEMPLO) -> bytes:
    """Cria um PDF de verdade em memória (uma lista de linhas por página)."""
    doc = pymupdf.open()
    for linhas in paginas:
        pagina = doc.new_page()
        for i, linha in enumerate(linhas):
            pagina.insert_text((50, 70 + i * 18), linha, fontsize=10)
    conteudo = doc.tobytes()
    doc.close()
    return conteudo


class GeradorSimulado:
    """Finge ser o Gemini e conta quantas vezes foi chamado."""

    def __init__(self):
        self.chamadas = 0

    def __call__(self, prompt, modelo_schema, instrucao):
        self.chamadas += 1
        return modelo_schema.model_validate(EXTRACAO_SIMULADA)


@pytest.fixture()
def gerador():
    return GeradorSimulado()


@pytest.fixture()
def client(gerador):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    Sessao = sessionmaker(bind=engine, autoflush=False)

    def _db():
        db = Sessao()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _db
    app.dependency_overrides[get_gerador] = lambda: gerador
    yield TestClient(app)
    app.dependency_overrides.clear()


def autenticar(client, email="ana@exemplo.com", senha="senha-segura-1", nome="Ana"):
    """Cadastra (se preciso), faz login e devolve o cabeçalho Authorization."""
    client.post("/auth/register", json={"nome": nome, "email": email, "senha": senha})
    resp = client.post("/auth/login", data={"username": email, "password": senha})
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def enviar_pdf(client, headers, conteudo=None, nome="edital.pdf"):
    conteudo = conteudo if conteudo is not None else gerar_pdf()
    return client.post(
        "/documents", headers=headers, files={"arquivo": (nome, conteudo, "application/pdf")}
    )
