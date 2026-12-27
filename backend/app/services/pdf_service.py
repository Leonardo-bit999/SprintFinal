import pymupdf


MAX_PDF_SIZE = 20 * 1024 * 1024  # 20 MB


class PDFProcessingError(Exception):
    """Erro durante o processamento do PDF."""


def extract_pdf_pages(pdf_bytes: bytes) -> list[dict]:
    """
    Extrai o texto de cada página de um PDF.

    Retorna uma lista com o número da página
    e o respectivo conteúdo textual.
    """

    if not pdf_bytes:
        raise PDFProcessingError("O arquivo está vazio.")

    if len(pdf_bytes) > MAX_PDF_SIZE:
        raise PDFProcessingError(
            "O arquivo ultrapassa o limite de 20 MB."
        )

    if b"%PDF-" not in pdf_bytes[:1024]:
        raise PDFProcessingError(
            "O arquivo enviado não é um PDF válido."
        )

    try:
        with pymupdf.open(
            stream=pdf_bytes,
            filetype="pdf"
        ) as document:

            if document.needs_pass:
                raise PDFProcessingError(
                    "Não aceitamos PDFs protegidos por senha."
                )

            if document.page_count == 0:
                raise PDFProcessingError(
                    "O PDF não possui páginas."
                )

            pages = []

            for page_number, page in enumerate(document, start=1):
                page_text = page.get_text("text").strip()

                pages.append({
                    "page_number": page_number,
                    "text": page_text,
                    "character_count": len(page_text)
                })

            if not any(page["text"] for page in pages):
                raise PDFProcessingError(
                    "Não foi encontrado texto selecionável. "
                    "Este PDF pode ser digitalizado e exigir OCR."
                )

            return pages

    except PDFProcessingError:
        raise

    except Exception as error:
        raise PDFProcessingError(
            "Não foi possível processar o arquivo PDF."
        ) from error