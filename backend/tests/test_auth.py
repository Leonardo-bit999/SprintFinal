from tests.conftest import autenticar


def test_cadastro_e_login(client):
    resp = client.post("/auth/register", json={"nome": "Ana", "email": "Ana@Exemplo.com", "senha": "senha-segura-1"})
    assert resp.status_code == 201
    assert resp.json()["email"] == "ana@exemplo.com"        # e-mail é normalizado
    assert "senha" not in resp.text                          # nunca devolve senha nem hash

    login = client.post("/auth/login", data={"username": "ana@exemplo.com", "password": "senha-segura-1"})
    assert login.status_code == 200
    token = login.json()["access_token"]
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200 and me.json()["nome"] == "Ana"


def test_email_duplicado(client):
    dados = {"nome": "Ana", "email": "ana@exemplo.com", "senha": "senha-segura-1"}
    assert client.post("/auth/register", json=dados).status_code == 201
    assert client.post("/auth/register", json=dados).status_code == 409


def test_validacao_do_cadastro(client):
    base = {"nome": "Ana", "email": "ana@exemplo.com", "senha": "senha-segura-1"}
    assert client.post("/auth/register", json={**base, "senha": "curta"}).status_code == 422
    assert client.post("/auth/register", json={**base, "email": "sem-arroba"}).status_code == 422
    assert client.post("/auth/register", json={**base, "senha": "ã" * 40}).status_code == 422  # >72 bytes


def test_login_errado_nao_revela_qual_campo(client):
    client.post("/auth/register", json={"nome": "Ana", "email": "ana@exemplo.com", "senha": "senha-segura-1"})
    senha_errada = client.post("/auth/login", data={"username": "ana@exemplo.com", "password": "outra-senha-9"})
    sem_usuario = client.post("/auth/login", data={"username": "nao@existe.com", "password": "senha-segura-1"})
    assert senha_errada.status_code == sem_usuario.status_code == 401
    assert senha_errada.json() == sem_usuario.json()


def test_rotas_protegidas_exigem_token(client):
    assert client.get("/auth/me").status_code == 401
    assert client.get("/documents").status_code == 401
    assert client.get("/auth/me", headers={"Authorization": "Bearer token-falso"}).status_code == 401


def test_senha_fica_so_como_hash(client):
    from app.models import User
    from app.database import get_db
    from app.main import app

    autenticar(client)
    db = next(app.dependency_overrides[get_db]())
    usuario = db.query(User).one()
    assert usuario.senha_hash != "senha-segura-1" and usuario.senha_hash.startswith("$2")
