"""Rotas que não dependem do banco: saúde, CORS e proteção por login."""

import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
ID = uuid.uuid4()


def test_health():
    assert client.get("/health").json() == {"status": "online"}


def test_cors_libera_o_frontend_configurado():
    resposta = client.options(
        "/documents/",
        headers={
            "Origin": "http://localhost:4200",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization",
        },
    )
    assert resposta.status_code == 200
    assert (
        resposta.headers["access-control-allow-origin"]
        == "http://localhost:4200"
    )


def test_cors_nao_libera_origem_desconhecida():
    resposta = client.options(
        "/documents/",
        headers={
            "Origin": "http://site-malicioso.com",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert "access-control-allow-origin" not in resposta.headers


def test_rotas_protegidas_exigem_login():
    pedidos = [
        ("get", "/documents/"),
        ("post", "/documents/preview"),
        ("post", "/documents/upload"),
        ("get", f"/documents/{ID}"),
        ("get", f"/documents/{ID}/analysis"),
        ("post", f"/documents/{ID}/analyze"),
        ("delete", f"/documents/{ID}"),
        ("post", f"/tasks/documents/{ID}/generate"),
        ("get", f"/tasks/documents/{ID}"),
        ("patch", f"/tasks/{ID}"),
        ("delete", f"/tasks/{ID}"),
        ("get", "/dashboard/summary"),
    ]
    for metodo, caminho in pedidos:
        resposta = getattr(client, metodo)(caminho)
        assert resposta.status_code == 401, (metodo, caminho)
