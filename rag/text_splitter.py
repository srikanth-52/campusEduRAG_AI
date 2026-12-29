
import re


def split_text_into_chunks(
    text,
    chunk_size=500,
    chunk_overlap=60,
    metadata=None
):
    if not text:
        return []

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")

    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be between 0 and chunk_size.")

    metadata = metadata or {}

    text = re.sub(r'\r\n?', '\n', text)
    text = re.sub(r'\t', ' ', text)
    text = re.sub(r' +', ' ', text)

    paragraphs = [
        paragraph.strip()
        for paragraph in text.split('\n\n')
        if paragraph.strip()
    ]

    raw_chunks = []
    current = ""

    def add_long_paragraph(paragraph):
        sentences = re.split(r'(?<=[.!?])\s+', paragraph)
        result = []
        buffer = ""

        for sentence in sentences:
            sentence = sentence.strip()

            if not sentence:
                continue

            if len(sentence) > chunk_size:
                if buffer:
                    result.append(buffer)
                    buffer = ""

                step = chunk_size - chunk_overlap

                for position in range(0, len(sentence), step):
                    result.append(sentence[position:position + chunk_size])

                continue

            candidate = f"{buffer} {sentence}".strip()

            if len(candidate) <= chunk_size:
                buffer = candidate
            else:
                if buffer:
                    result.append(buffer)

                overlap = buffer[-chunk_overlap:] if chunk_overlap else ""
                buffer = f"{overlap} {sentence}".strip()

        if buffer:
            result.append(buffer)

        return result

    for paragraph in paragraphs:
        if len(paragraph) > chunk_size:
            if current:
                raw_chunks.append(current)
                current = ""

            raw_chunks.extend(add_long_paragraph(paragraph))
            continue

        candidate = f"{current}\n\n{paragraph}".strip()

        if len(candidate) <= chunk_size:
            current = candidate
        else:
            if current:
                raw_chunks.append(current)

            overlap = current[-chunk_overlap:] if chunk_overlap else ""
            current = f"{overlap} {paragraph}".strip()

    if current:
        raw_chunks.append(current)

    formatted_chunks = []

    document_id = metadata.get("doc_id", "doc")

    for index, chunk_text in enumerate(raw_chunks):
        chunk_text = chunk_text.strip()

        if not chunk_text:
            continue

        formatted_chunks.append({
            "id": f"{document_id}_chunk_{index}",
            "text": chunk_text,
            "chunk_index": index,
            "metadata": metadata.copy()
        })

    return formatted_chunks
