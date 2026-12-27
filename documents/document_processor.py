import os
import pypdf
from django.utils import timezone
from rag.text_splitter import split_text_into_chunks
from rag.vector_store import get_vector_store

def extract_text_from_file(file_path):
    """Extract raw text from PDF, TXT, MD, and other document formats."""
    if not os.path.exists(file_path):
        return ""

    ext = os.path.splitext(file_path)[1].lower()
    text = ""

    if ext == '.pdf':
        try:
            reader = pypdf.PdfReader(file_path)
            pages_text = []
            for i, page in enumerate(reader.pages):
                extracted = page.extract_text()
                if extracted:
                    pages_text.append(f"[Page {i+1}]\n{extracted}")
            text = "\n\n".join(pages_text)
        except Exception as e:
            print(f"Error reading PDF {file_path}: {e}")
            # Fallback reading as text if possible
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    text = f.read()
            except Exception:
                pass

    elif ext in ('.txt', '.md', '.csv', '.json', '.html'):
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                text = f.read()
        except Exception as e:
            print(f"Error reading text file {file_path}: {e}")

    return text.strip()

def process_and_index_document(college_doc):
    """Extracts text from a CollegeDocument, splits into chunks, and saves to Vector Store."""
    file_path = college_doc.file.path
    raw_text = extract_text_from_file(file_path)

    if not raw_text:
        # Fallback to description if document text is empty
        raw_text = college_doc.description or college_doc.title

    # Header metadata context for chunks
    doc_meta_header = f"DOCUMENT: {college_doc.title}\nTYPE: {college_doc.get_document_type_display()}"
    if college_doc.department:
        doc_meta_header += f"\nDEPARTMENT: {college_doc.department.name} ({college_doc.department.code})"
    if college_doc.subject:
        doc_meta_header += f"\nSUBJECT: {college_doc.subject.name} ({college_doc.subject.code})"

    full_content = f"{doc_meta_header}\n\nCONTENT:\n{raw_text}"

    # Split into chunks
    chunks = split_text_into_chunks(
        text=full_content,
        chunk_size=500,
        chunk_overlap=60,
        metadata={
            'doc_id': college_doc.id,
            'title': college_doc.title,
            'doc_type': college_doc.document_type,
            'doc_type_display': college_doc.get_document_type_display(),
            'department_code': college_doc.department.code if college_doc.department else 'ALL',
            'department_name': college_doc.department.name if college_doc.department else 'All Departments',
            'subject_code': college_doc.subject.code if college_doc.subject else 'N/A',
            'file_url': college_doc.file.url if college_doc.file else '',
        }
    )

    if chunks:
        vector_store = get_vector_store()
        # Remove existing chunks for this doc_id if re-indexing
        vector_store.delete_documents_by_metadata('doc_id', college_doc.id)
        vector_store.add_chunks(chunks)

        college_doc.is_indexed_in_rag = True
        college_doc.chunk_count = len(chunks)
        college_doc.indexed_at = timezone.now()
        college_doc.save(update_fields=['is_indexed_in_rag', 'chunk_count', 'indexed_at'])

    return len(chunks)
