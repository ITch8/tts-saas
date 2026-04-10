from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from redis import Redis
from rq import Queue

from config import settings
from db import SessionLocal
from models import Job
from tts_engine import synthesize_to_mp3

redis_conn = Redis.from_url(settings.redis_url)
queue = Queue("tts", connection=redis_conn)


def run_tts_job(job_id: str) -> None:
    db = SessionLocal()
    try:
        job = db.get(Job, job_id)
        if not job:
            return
        job.status = "running"
        job.updated_at = datetime.now(UTC)
        db.commit()

        out = Path(settings.audio_dir) / f"{job_id}.mp3"
        synthesize_to_mp3(job.text, job.voice, job.speed, out)

        job.status = "succeeded"
        job.audio_path = str(out)
        job.error = None
        job.updated_at = datetime.now(UTC)
        db.commit()
    except Exception as e:
        db.rollback()
        job = db.get(Job, job_id)
        if job:
            job.status = "failed"
            job.error = str(e)[:4000]
            job.updated_at = datetime.now(UTC)
            db.commit()
        raise
    finally:
        db.close()


def enqueue_new_job(job_id: str) -> None:
    queue.enqueue(run_tts_job, job_id, job_timeout=3600)
