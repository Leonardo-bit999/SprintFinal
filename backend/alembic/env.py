from logging.config import fileConfig
from pathlib import Path
import sys

from alembic import context
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.pool import NullPool


# Garante que o backend esteja disponível para os imports
BACKEND_DIR = Path(__file__).resolve().parents[1]

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


# Importações do projeto
from app.core.config import settings
from app.database.connection import Base
from app.models import User


# Configuração do Alembic
config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)


# Verifica se a conexão direta está configurada
if not settings.database_url_unpooled:
    raise RuntimeError(
        "DATABASE_URL_UNPOOLED não foi configurada."
    )


# Prepara a conexão direta do PostgreSQL
database_url = make_url(
    settings.database_url_unpooled
).set(
    drivername="postgresql+psycopg"
)


# Metadados das tabelas do SQLAlchemy
target_metadata = Base.metadata


def run_migrations_offline():
    """Executa migrações sem criar uma conexão ativa."""

    context.configure(
        url=database_url.render_as_string(hide_password=False),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    """Executa migrações utilizando conexão com o banco."""

    connectable = create_engine(
        database_url,
        poolclass=NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()

    connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()