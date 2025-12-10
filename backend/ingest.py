from __future__ import annotations

from pathlib import Path
from typing import Optional

from PyPDF2 import PdfReader
from youtube_transcript_api import YouTubeTranscriptApi, NoTranscriptFound

from .schemas import DocumentCreate


def ingest_pdf(path: str, title: Optional[str] = None) -> DocumentCreate:
    pdf_path = Path(path)
    reader = PdfReader(str(pdf_path))
    pages = [page.extract_text() or "" for page in reader.pages]
    content = "\n\n".join(pages)
    return DocumentCreate(
        title=title or pdf_path.stem,
        source_type="pdf",
        source=str(pdf_path),
        content=content,
    )


def ingest_youtube(video_url: str, title: Optional[str] = None) -> DocumentCreate:
    video_id = video_url.split("v=")[-1].split("&")[0]
    try:
        transcript = YouTubeTranscriptApi.get_transcript(video_id)
        content = "\n".join([chunk["text"] for chunk in transcript])
    except NoTranscriptFound:
        content = "Transcript not found. Provide manual notes or another source."
    return DocumentCreate(
        title=title or f"YouTube {video_id}",
        source_type="youtube",
        source=video_url,
        content=content,
    )

