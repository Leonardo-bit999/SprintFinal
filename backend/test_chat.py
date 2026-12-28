
import uuid

from app.database.connection import SessionLocal
from app.services.retrieval_service import retrieve_relevant_chunks
from app.services.chat_service import generate_chat_answer


DOCUMENT_ID = uuid.UUID(
    "7c88ce1c-5780-4657-a087-405e8267ba9b"
)

QUESTION = (
    "Quais documentos preciso apresentar "
    "no momento da inscrição?"
)


def main():
    db = SessionLocal()

    try:
        # Primeiro recupera os trechos do edital.
        chunks = retrieve_relevant_chunks(
            db=db,
            document_id=DOCUMENT_ID,
            question=QUESTION,
            top_k=5,
        )

        print("\nTrechos recuperados:", len(chunks))

        # Depois gera a resposta com o Gemini.
        result = generate_chat_answer(
            question=QUESTION,
            retrieved_chunks=chunks,
        )

        print("\nRESPOSTA:")
        print(result["answer"])

        print("\nFONTES:")
        for source in result["sources"]:
            print(
                f"Páginas {source['page_start']}-"
                f"{source['page_end']}"
            )
            print(source["excerpt"])
            print()

        print(
            "Contexto insuficiente:",
            result["insufficient_context"],
        )

    finally:
        db.close()


if __name__ == "__main__":
    main()
