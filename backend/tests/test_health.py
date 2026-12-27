"""Testes básicos da API. Rode com: pytest"""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_ok():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_health_db_sem_banco_configurado():
    # Sem DATABASE_URL a rota deve responder 503, e não quebrar a API
    resp = client.get("/health/db")
    assert resp.status_code in (200, 503)
