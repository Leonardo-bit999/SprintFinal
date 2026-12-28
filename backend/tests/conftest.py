"""Configuração dos testes.

As variáveis abaixo precisam existir ANTES de importar o app, porque
`Settings` exige DATABASE_URL e JWT_SECRET_KEY. Nenhum teste deste
diretório acessa banco, internet ou o Gemini.
"""

import os

os.environ.setdefault("DATABASE_URL", "postgresql://u:p@localhost:5432/teste")
os.environ.setdefault("JWT_SECRET_KEY", "chave-somente-para-testes")
os.environ.setdefault("CORS_ORIGINS", "http://localhost:4200")
