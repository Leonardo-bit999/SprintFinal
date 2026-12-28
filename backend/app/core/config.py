from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    database_url: str
    database_url_unpooled: str | None = None

    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.8-flash"

    gemini_embedding_model: str = "gemini-embedding-001"
    gemini_embedding_dimensions: int = 768

    jwt_secret_key: str
    access_token_expire_minutes: int = 60

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )
    storage_backend: str = "local"
    upload_dir: str = "storage/documents"

    r2_endpoint_url: str | None = None
    r2_access_key_id: str | None = None
    r2_secret_access_key: str | None = None
    r2_bucket_name: str | None = None

    # Endereços do frontend autorizados a chamar a API (separados por vírgula).
    # Em produção, coloque aqui a URL do frontend publicado.
    cors_origins: str = "http://localhost:4200"

    # Controle de consumo da API de embeddings (ajuste pelo .env se precisar).
    embedding_batch_size: int = 4
    embedding_batch_pause_seconds: int = 10

    @property
    def cors_origins_list(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]


settings = Settings()