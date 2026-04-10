from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from config import settings
from db import Base, engine, get_db
from models import Job
from schemas import JobCreate, JobOut
from tasks import enqueue_new_job


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    Path(settings.audio_dir).mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(title="Kokoro Text TTS SaaS", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/api/jobs", response_model=JobOut)
def create_job(body: JobCreate, db: Session = Depends(get_db)):
    if len(body.text) > settings.max_text_chars:
        raise HTTPException(
            400, detail=f"Text exceeds {settings.max_text_chars} characters"
        )
    jid = str(uuid.uuid4())
    voice = body.voice or settings.default_voice
    job = Job(
        id=jid,
        status="pending",
        text=body.text,
        voice=voice,
        speed=body.speed,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    enqueue_new_job(jid)
    return job


@app.get("/api/jobs/{job_id}", response_model=JobOut)
def get_job(job_id: str, db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@app.get("/api/jobs/{job_id}/audio")
def get_audio(job_id: str, db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job or job.status != "succeeded" or not job.audio_path:
        raise HTTPException(status_code=404, detail="Audio not ready")
    path = Path(job.audio_path)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Audio file missing")
    return FileResponse(
        path, media_type="audio/mpeg", filename=f"{job_id}.mp3"
    )


@app.get("/healthz")
def healthz():
    return {"ok": True}
