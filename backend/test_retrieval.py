
import uuid

from app.database.connection import SessionLocal
from app.services.retrieval_service import retrieve_relevant_chunks


DOCUMENT_ID = uuid.UUID(
    "7c88ce1c-5780-4657-a087-405e8267ba9b"
)

QUESTION = "Quais são os documentos exigidos para participar deste edital?"


def main():
    db = SessionLocal()

    try:
        results = retrieve_relevant_chunks(
            db=db,
            document_id=DOCUMENT_ID,
            question=QUESTION,
            top_k=5,
        )

        print("\nPERGUNTA:")
        print(QUESTION)

        print(f"\nRESULTADOS ENCONTRADOS: {len(results)}")

        for index, result in enumerate(results, start=1):
            print(f"\n--- RESULTADO {index} ---")
            print("Página inicial:", result["page_start"])
            print("Página final:", result["page_end"])
            print("Distância:", round(result["distance"], 4))
            print("Conteúdo:")
            print(result["content"][:700])

    finally:
        db.close()


if __name__ == "__main__":
    main()
