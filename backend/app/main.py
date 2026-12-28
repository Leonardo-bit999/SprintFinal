from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.core.config import settings
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database.connection import get_db

from app.api.routes.documents import router as documents_router

from app.api.routes.auth import router as auth_router

from app.api.routes.chat import router as chat_router

from app.api.routes.tasks import router as tasks_router

from app.api.routes.dashboard import router as dashboard_router

app = FastAPI(
    title="Edital Inteligente",
    description="API para análise e organização de editais com inteligência artificial.",
    version="1.0.0"
)

# Permite que o frontend (outro endereço) chame a API pelo navegador.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents_router)
app.include_router(auth_router)
app.include_router(chat_router)
app.include_router(tasks_router)
app.include_router(dashboard_router)

@app.get("/")
def home():
    return {
        "message": "Bem-vindo à API do Edital Inteligente!"
    }


@app.get("/health")
def health_check():
    return {
        "status": "online"
    }


@app.get("/db-check")
def database_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))

        # Não expõe o nome do banco: a rota não exige login.
        return {"status": "connected"}

    except SQLAlchemyError as error:
        print(f"Erro ao conectar ao banco de dados: {error!r}")
        raise HTTPException(
            status_code=503,
            detail="Não foi possível conectar ao PostgreSQL."
        ) from error
