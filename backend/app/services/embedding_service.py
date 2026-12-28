
import math
import re
import time
from functools import lru_cache

from google import genai
from google.genai import errors, types

from app.core.config import settings


# Controle de consumo da API
BATCH_SIZE = settings.embedding_batch_size
BATCH_PAUSE_SECONDS = settings.embedding_batch_pause_seconds
MAX_ATTEMPTS = 3


class EmbeddingServiceError(Exception):
    pass


@lru_cache
def get_embedding_client():
    if not settings.gemini_api_key:
        raise EmbeddingServiceError(
            "A chave do Gemini não foi configurada."
        )

    return genai.Client(
        api_key=settings.gemini_api_key
    )


def get_retry_delay(error, attempt: int) -> int:
    """Identifica quanto tempo esperar antes de repetir uma requisição."""

    error_message = str(error)

    patterns = [
        r"retryDelay['\"]?\s*:\s*['\"]([\d.]+)s",
        r"retry in ([\d.]+)s",
    ]

    for pattern in patterns:
        match = re.search(
            pattern,
            error_message,
            re.IGNORECASE,
        )

        if match:
            return max(1, math.ceil(float(match.group(1))))

    # Espera progressiva caso a API não informe o intervalo.
    return 2 ** attempt


def embed_texts(
    texts: list[str],
    task_type: str,
) -> list[list[float]]:
    """Gera embeddings em lotes, controlando o consumo da API."""

    if not texts:
        return []

    all_embeddings = []

    try:
        client = get_embedding_client()

        total_batches = math.ceil(len(texts) / BATCH_SIZE)

        for start in range(0, len(texts), BATCH_SIZE):
            batch = texts[start:start + BATCH_SIZE]
            batch_number = (start // BATCH_SIZE) + 1

            print(
                f"Gerando embeddings: lote "
                f"{batch_number}/{total_batches}..."
            )

            for attempt in range(1, MAX_ATTEMPTS + 1):
                try:
                    response = client.models.embed_content(
                        model=settings.gemini_embedding_model,
                        contents=batch,
                        config=types.EmbedContentConfig(
                            task_type=task_type,
                            output_dimensionality=(
                                settings.gemini_embedding_dimensions
                            ),
                        ),
                    )

                    if not response.embeddings:
                        raise EmbeddingServiceError(
                            "O Gemini não retornou embeddings."
                        )

                    if len(response.embeddings) != len(batch):
                        raise EmbeddingServiceError(
                            "Quantidade de embeddings diferente "
                            "da quantidade de textos."
                        )

                    batch_embeddings = []

                    for item in response.embeddings:
                        if item.values is None:
                            raise EmbeddingServiceError(
                                "Um embedding foi retornado sem valores."
                            )

                        if (
                            len(item.values)
                            != settings.gemini_embedding_dimensions
                        ):
                            raise EmbeddingServiceError(
                                "Dimensão de embedding inesperada."
                            )

                        batch_embeddings.append(
                            [float(value) for value in item.values]
                        )

                    all_embeddings.extend(batch_embeddings)

                    break

                except errors.APIError as error:
                    error_code = getattr(error, "code", None)

                    retryable_codes = (429, 500, 502, 503, 504)

                    if (
                        error_code in retryable_codes
                        and attempt < MAX_ATTEMPTS
                    ):
                        wait_time = get_retry_delay(
                            error,
                            attempt,
                        )

                        print(
                            f"Erro {error_code} na geração de embeddings. "
                            f"Tentativa {attempt}/{MAX_ATTEMPTS}. "
                            f"Aguardando {wait_time}s..."
                        )

                        time.sleep(wait_time)
                        continue

                    raise EmbeddingServiceError(
                        f"Erro na API de embeddings "
                        f"(código {error_code}): {error.message}"
                    ) from error

            else:
                raise EmbeddingServiceError(
                    "Não foi possível gerar os embeddings "
                    "após várias tentativas."
                )

            # Respeita o intervalo entre lotes.
            if batch_number < total_batches:
                print(
                    f"Aguardando {BATCH_PAUSE_SECONDS}s "
                    "para continuar..."
                )

                time.sleep(BATCH_PAUSE_SECONDS)

        return all_embeddings

    except EmbeddingServiceError:
        raise

    except Exception as error:
        raise EmbeddingServiceError(
            f"Não foi possível gerar os embeddings: {error}"
        ) from error
