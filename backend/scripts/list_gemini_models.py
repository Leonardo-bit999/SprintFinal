from google import genai

from app.core.config import settings


client = genai.Client(
    api_key=settings.gemini_api_key
)

print("Modelos disponíveis para sua chave:\n")

for model in client.models.list():
    name = getattr(model, "base_model_id", None) or model.name

    actions = (
        getattr(model, "supported_actions", None)
        or getattr(model, "supported_generation_methods", None)
        or []
    )

    if "generateContent" in actions:
        print(
            f"Modelo: {name}\n"
            f"Nome: {model.display_name}\n"
            f"Operações: {actions}\n"
        )