import pymupdf
import pytest

from app.services.pdf_service import PDFProcessingError, extract_pdf_pages


def make_pdf(paginas: list[str]) -> bytes:
    doc = pymupdf.open()
    for texto in paginas:
        pagina = doc.new_page()
        if texto:
            pagina.insert_text((72, 72), texto)
    return doc.tobytes()


def test_extrai_texto_por_pagina():
    paginas = extract_pdf_pages(make_pdf(["Inscrições até 10", "Prova em 20"]))
    assert [p["page_number"] for p in paginas] == [1, 2]
    assert "Inscrições" in paginas[0]["text"]
    assert "Prova" in paginas[1]["text"]


def test_arquivo_vazio():
    with pytest.raises(PDFProcessingError):
        extract_pdf_pages(b"")


def test_arquivo_que_nao_e_pdf():
    with pytest.raises(PDFProcessingError, match="PDF válido"):
        extract_pdf_pages(b"isto nao e um pdf" * 10)


def test_pdf_corrompido():
    with pytest.raises(PDFProcessingError):
        extract_pdf_pages(b"%PDF-1.7\nlixo sem estrutura")


def test_pdf_sem_texto_selecionavel_pede_ocr():
    with pytest.raises(PDFProcessingError, match="OCR"):
        extract_pdf_pages(make_pdf(["", ""]))
