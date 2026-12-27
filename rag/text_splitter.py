import re

def split_text_into_chunks(text, chunk_size=500, chunk_overlap=60, metadata=None):
    """
    Recursively splits text into overlapping chunks of approximately chunk_size characters.
    Preserves paragraph breaks, sentence boundaries, and attaches metadata.
    """
    if not text:
        return []

    metadata = metadata or {}
    
    # Clean text
    text = re.sub(r'\r\n', '\n', text)
    text = re.sub(r'\t', ' ', text)
    text = re.sub(r' +', ' ', text)

    paragraphs = text.split('\n\n')
    raw_chunks = []
    current_chunk = ""

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue

        if len(current_chunk) + len(para) + 2 <= chunk_size:
            if current_chunk:
                current_chunk += "\n\n" + para
            else:
                current_chunk = para
        else:
            if current_chunk:
                raw_chunks.append(current_chunk)
                # Apply overlap by keeping the tail of current_chunk
                if chunk_overlap > 0 and len(current_chunk) > chunk_overlap:
                    overlap_part = current_chunk[-chunk_overlap:]
                    # Try to break on space
                    space_idx = overlap_part.find(' ')
                    if space_idx != -1:
                        overlap_part = overlapPart = overlap_part[space_idx+1:]
                    current_chunk = overlap_part + "\n\n" + para
                else:
                    current_chunk = para
            else:
                # Paragraph itself is larger than chunk_size, split by sentences or characters
                sentences = re.split(r'(?<=[.!?])\s+', para)
                for sent in sentences:
                    if len(current_chunk) + len(sent) + 1 <= chunk_size:
                        if current_chunk:
                            current_chunk += " " + sent
                        else:
                            current_chunk = sent
                    else:
                        if current_chunk:
                            raw_chunks.append(current_chunk)
                        if len(sent) > chunk_size:
                            # Hard split very long sentence
                            for i in range(0, len(sent), chunk_size - chunk_overlap):
                                raw_chunks.append(sent[i:i+chunk_size])
                            current_chunk = ""
                        else:
                            current_chunk = sent

    if current_chunk:
        raw_chunks.append(current_chunk)

    # Format chunks with chunk index and metadata
    formatted_chunks = []
    for idx, chunk_text in enumerate(raw_chunks):
        chunk_text = chunk_text.strip()
        if chunk_text:
            chunk_data = {
                'id': f"{metadata.get('doc_id', 'doc')}_chunk_{idx}",
                'text': chunk_text,
                'chunk_index': idx,
                'metadata': metadata.copy()
            }
            formatted_chunks.append(chunk_data)

    return formatted_chunks
