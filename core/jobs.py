import uuid
from typing import Any, Optional
from db.models.job_model import JobModel
from db.db import SessionLocal
from sqlalchemy.orm import Session
import json


def create_job_db(job_type: str, db: Optional[Session] = None) -> str:
    job_id = str(uuid.uuid4())
    close = False
    if db is None:
        db = SessionLocal()
        close = True
    job = JobModel(id=job_id, type=job_type, status="pending")
    db.add(job)
    db.commit()
    if close:
        db.close()
    return job_id


def set_job_status_db(job_id: str, status: str, result: Any = None, db: Optional[Session] = None) -> None:
    close = False
    if db is None:
        db = SessionLocal()
        close = True
    job = db.query(JobModel).filter(JobModel.id == job_id).first()
    if job:
        job.status = status
        # serialize result to JSON string for storage (DB TEXT column)
        if result is None:
            job.result = None
        else:
            try:
                job.result = json.dumps(result)
            except Exception:
                # fallback to str() if not JSON serializable
                job.result = str(result)
        db.add(job)
        db.commit()
    if close:
        db.close()


def get_job_db(job_id: str, db: Optional[Session] = None):
    close = False
    if db is None:
        db = SessionLocal()
        close = True
    job = db.query(JobModel).filter(JobModel.id == job_id).first()
    if close:
        db.close()
    return job
