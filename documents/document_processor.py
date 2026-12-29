from io import BytesIO
import os

from django.db import transaction
from django.utils import timezone
from pypdf import PdfReader

from rag.text_splitter import split_text_into_chunks
from rag.vector_store import get_vector_store


def extract_text_from_pdf(file_bytes):
    reader = PdfReader(BytesIO(file_bytes))
    pages = []

    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            pages.append(page_text)

    return "\n\n".join(pages)


def extract_text_from_bytes(file_bytes, filename=""):
    """Extract readable text from PDF, TXT, MD, CSV, and other text files."""
    ext = os.path.splitext(filename or "")[1].lower()

    if ext == ".pdf":
        return extract_text_from_pdf(file_bytes)

    if ext in (".txt", ".md", ".csv", ".json", ".log"):
        return file_bytes.decode("utf-8", errors="ignore")

    # Fallback: try PDF first if header matches, otherwise decode as UTF-8 text
    if file_bytes.startswith(b"%PDF"):
        return extract_text_from_pdf(file_bytes)

    return file_bytes.decode("utf-8", errors="ignore")


def process_and_index_document(college_doc):
    if not college_doc.file:
        raise ValueError("The document does not have an uploaded file.")

    with college_doc.file.open("rb") as file_object:
        file_bytes = file_object.read()

    if not file_bytes:
        raise ValueError("The uploaded document is empty.")

    text = extract_text_from_bytes(file_bytes, college_doc.file.name)

    if not text.strip():
        raise ValueError(
            "No readable text was extracted from this document. "
            "Scanned PDFs may require OCR."
        )

    dept_name = college_doc.department.name if college_doc.department else "General"
    dept_code = college_doc.department.code if college_doc.department else "ALL"
    subject_name = str(college_doc.subject) if college_doc.subject else ""

    try:
        file_url = college_doc.file.url or ""
    except Exception:
        file_url = ""

    metadata = {
        "doc_id": college_doc.id,
        "title": college_doc.title,
        "doc_type": college_doc.document_type,
        "doc_type_display": college_doc.get_document_type_display(),
        "department": dept_name,
        "department_name": dept_name,
        "department_code": dept_code,
        "subject": subject_name,
        "description": college_doc.description or "",
        "file_name": college_doc.file.name,
        "file_url": file_url,
    }

    chunks = split_text_into_chunks(
        text,
        chunk_size=500,
        chunk_overlap=60,
        metadata=metadata,
    )

    if not chunks:
        raise ValueError("No text chunks were generated.")

    vector_store = get_vector_store()

    with transaction.atomic():
        vector_store.delete_documents_by_metadata({"doc_id": college_doc.id}, rebuild=False)
        vector_store.add_chunks(chunks, rebuild=True)

        college_doc.is_indexed_in_rag = True
        college_doc.chunk_count = len(chunks)
        college_doc.indexed_at = timezone.now()
        college_doc.save(
            update_fields=[
                "is_indexed_in_rag",
                "chunk_count",
                "indexed_at",
            ]
        )

    return len(chunks)
