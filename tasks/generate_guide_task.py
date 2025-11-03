import time
from db.db import SessionLocal
from db.models.guide_model import GuideModel
from db.models.comment_model import CommentModel
from core.jobs import set_job_status_db
from core.ai import generate_feedback_or_fallback

try:
    from celery_app import celery
except Exception:  # pragma: no cover - Celery optional
    celery = None


def _run_generate(job_id: str, delay: int = 1):
    db = SessionLocal()
    try:
        set_job_status_db(job_id, "running", db=db)
        time.sleep(delay)
        guides = db.query(GuideModel).all()
        for g in guides:
            comments = [c.content for c in db.query(CommentModel).filter(CommentModel.guide_id == g.id).all()]
            # Use AI helper (HuggingFace) if configured, otherwise fallback
            feedback = generate_feedback_or_fallback(g.content or "", comments)
            # feedback contains summary, tips, improved_content
            g.content = feedback.get("improved_content", g.content)
            db.add(g)
        db.commit()
    finally:
        db.close()
    set_job_status_db(job_id, "completed", result={"message": "guides generated"})


if celery is not None:
    @celery.task(name="tasks.generate_guide_task.generate_guides")
    def generate_guides(job_id: str, delay: int = 1):
        return _run_generate(job_id, delay)
else:  # provide a fallback callable for local use
    def generate_guides(job_id: str, delay: int = 1):
        return _run_generate(job_id, delay)
