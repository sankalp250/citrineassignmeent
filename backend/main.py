from __future__ import annotations

import os
from typing import List, Optional

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from .db import Base, engine, get_db
from .groq_client import build_chat_completion
from .ingest import ingest_pdf, ingest_youtube
from .models import Document, Interaction
from .schemas import (
    DocumentCreate,
    DocumentRead,
    QARequest,
    QAResponse,
    VideoSummaryRequest,
    VideoSummaryResponse,
)


Base.metadata.create_all(bind=engine)

app = FastAPI(title="NotebookLM-Inspired Study Tool", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend")
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/ingest/pdf", response_model=DocumentRead)
def create_pdf_document(path: str, db: Session = Depends(get_db)):
    doc = ingest_pdf(path)
    return _save_document(doc, db)


@app.post("/api/ingest/youtube", response_model=DocumentRead)
def create_youtube_document(url: str, db: Session = Depends(get_db)):
    doc = ingest_youtube(url)
    return _save_document(doc, db)


@app.get("/api/documents", response_model=List[DocumentRead])
def list_documents(db: Session = Depends(get_db)):
    docs = db.query(Document).order_by(Document.created_at.desc()).all()
    return docs


def _save_document(doc: DocumentCreate, db: Session) -> Document:
    db_doc = Document(
        title=doc.title,
        source_type=doc.source_type,
        source=doc.source,
        content=doc.content,
    )
    db.add(db_doc)
    db.commit()
    db.refresh(db_doc)
    return db_doc


def _get_context(document_id: Optional[int], db: Session) -> str:
    if document_id:
        doc = db.query(Document).filter(Document.id == document_id).first()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        return doc.content[:6000]
    # fallback: combine recent docs
    docs = db.query(Document).order_by(Document.created_at.desc()).limit(3).all()
    return "\n\n".join([d.content[:2000] for d in docs])


def _parse_teacher_student(raw: str) -> tuple[str, str]:
    # Very lightweight parser to split on labels; defaults to whole content as teacher.
    lowered = raw.lower()
    teacher_marker = lowered.find("teacher:")
    student_marker = lowered.find("student:")
    if teacher_marker != -1 and student_marker != -1:
        if teacher_marker < student_marker:
            teacher_text = raw[teacher_marker + len("teacher:") : student_marker].strip()
            student_text = raw[student_marker + len("student:") :].strip()
        else:
            student_text = raw[student_marker + len("student:") : teacher_marker].strip()
            teacher_text = raw[teacher_marker + len("teacher:") :].strip()
    elif teacher_marker != -1:
        teacher_text = raw[teacher_marker + len("teacher:") :].strip()
        student_text = "Can you explain another angle?"
    elif student_marker != -1:
        student_text = raw[student_marker + len("student:") :].strip()
        teacher_text = "Here is the core explanation based on the materials."
    else:
        teacher_text = raw.strip()
        student_text = "Thanks! I understand better now."
    return teacher_text, student_text


@app.post("/api/qa", response_model=QAResponse)
def qa(request: QARequest, db: Session = Depends(get_db)):
    context = _get_context(request.document_id, db)
    system_prompt = (
        "You are a helpful economics tutor. Produce a short two-turn dialogue. "
        "Respond as 'Teacher:' then 'Student:' in one message. Keep it concise and grounded in the context."
    )
    user_prompt = (
        f"Student question: {request.question}\n\n"
        f"Context from materials:\n{context}"
    )
    completion = build_chat_completion(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
    )
    teacher_turn, student_turn = _parse_teacher_student(completion)

    interaction = Interaction(
        role="student", message=request.question, document_id=request.document_id or 0
    )
    db.add(interaction)
    interaction_reply = Interaction(
        role="teacher", message=teacher_turn, document_id=request.document_id or 0
    )
    db.add(interaction_reply)
    db.commit()

    return QAResponse(
        answer=completion,
        teacher_turn=teacher_turn,
        student_turn=student_turn,
        document_id=request.document_id,
    )


@app.post("/api/video-summary", response_model=VideoSummaryResponse)
def video_summary(request: VideoSummaryRequest, db: Session = Depends(get_db)):
    context = _get_context(request.document_id, db)
    system_prompt = (
        "Act as a script writer for a 2-minute explainer video. "
        "Return a title and 4-6 bullet tips. Be concise."
    )
    user_prompt = (
        f"Create a short video outline from these study materials. "
        f"{request.prompt}\n\nContext:\n{context}"
    )
    completion = build_chat_completion(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.4,
    )
    lines = [line.strip("-• ").strip() for line in completion.splitlines() if line.strip()]
    title = lines[0] if lines else "Video Summary"
    bullets = lines[1:7] if len(lines) > 1 else ["Key points will appear here."]
    return VideoSummaryResponse(title=title, bullets=bullets)


@app.get("/")
def root():
    return {"message": "Study tool backend running. Open /static/index.html for UI."}

