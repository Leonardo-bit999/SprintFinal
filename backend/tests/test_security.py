import jwt

from app.core.config import settings
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)


def test_senha_nunca_fica_em_texto_puro():
    hashed = hash_password("senha-segura-123")
    assert hashed != "senha-segura-123"
    assert verify_password("senha-segura-123", hashed)
    assert not verify_password("outra-senha", hashed)


def test_token_carrega_o_usuario_e_expira():
    token = create_access_token("abc-123")
    dados = jwt.decode(
        token, settings.jwt_secret_key, algorithms=["HS256"]
    )
    assert dados["sub"] == "abc-123"
    assert "exp" in dados
