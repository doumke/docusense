from dataclasses import dataclass
from io import BytesIO
from pypdf import PdfReader


@dataclass
class PageChunk:
    page_number: int
    chunk_index: int
    content: str


def extract_and_chunk_pdf(
    file_bytes: bytes,
    chunk_size: int = 900,
    overlap: int = 150,
) -> tuple[int, list[PageChunk]]:
    reader = PdfReader(BytesIO(file_bytes))
    page_count = len(reader.pages)
    chunks: list[PageChunk] = []
    chunk_index = 0

    for page_idx, page in enumerate(reader.pages, start=1):
        raw_text = page.extract_text() or ""
        cleaned_text = " ".join(raw_text.split())
        if not cleaned_text:
            continue

        start = 0
        text_length = len(cleaned_text)
        while start < text_length:
            end = min(start + chunk_size, text_length)
            piece = cleaned_text[start:end].strip()
            if piece:
                chunks.append(
                    PageChunk(
                        page_number=page_idx,
                        chunk_index=chunk_index,
                        content=piece,
                    )
                )
                chunk_index += 1
            if end == text_length:
                break
            start += chunk_size - overlap

    return page_count, chunks
