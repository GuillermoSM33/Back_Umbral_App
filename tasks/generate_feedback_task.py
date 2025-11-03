from db.db import SessionLocal
from db.models.guide_model import GuideModel
from db.models.comment_model import CommentModel
from db.models.notification_model import NotificationModel
from db.models.user_model import UserModel, RoleModel
from db.models.subscription_model import SubscriptionModel
from core.jobs import set_job_status_db
from core.ai import generate_feedback_or_fallback
import time

try:
    from celery_app import celery
except Exception:  # Celery optional
    celery = None


def _run_generate_feedback(job_id: str, guide_id: int, delay: int = 1):
    db = SessionLocal()
    try:
        set_job_status_db(job_id, "running", db=db)
        time.sleep(delay)
        g = db.query(GuideModel).filter(GuideModel.id == guide_id).first()
        if not g:
            set_job_status_db(job_id, "failed", result={"error": "guide not found"}, db=db)
            return
        comments = [c.content for c in db.query(CommentModel).filter(CommentModel.guide_id == guide_id).all()]
        feedback = generate_feedback_or_fallback(g.content or "", comments)

        # Optionally persist an improved content snapshot somewhere; for now leave guide content unchanged

        # Create notifications for subscribers + author + admins
        recipients = set()

        # author
        if g.author_id:
            recipients.add(g.author_id)

        # subscribers
        subs = db.query(SubscriptionModel).filter(SubscriptionModel.guide_id == guide_id).all()
        for s in subs:
            recipients.add(s.user_id)

        # admins
        admins = db.query(UserModel).join(RoleModel).filter(RoleModel.name == "admin").all()
        for a in admins:
            recipients.add(a.id)

        # create notifications only for users who still have notify_on_feedback True
        for uid in recipients:
            u = db.query(UserModel).filter(UserModel.id == uid).first()
            if not u:
                continue
            if not getattr(u, "notify_on_feedback", True):
                continue
            title = f"Nuevo feedback para guía: {g.title}"
            body = feedback.get("summary", "Se generó nuevo feedback.")
            n = NotificationModel(user_id=uid, title=title, body=body)
            db.add(n)
        db.commit()
    finally:
        db.close()
    set_job_status_db(job_id, "completed", result={"message": "feedback generated", "guide_id": guide_id}, db=None)


if celery is not None:
    @celery.task(name="tasks.generate_feedback_task.generate_feedback")
    def generate_feedback(job_id: str, guide_id: int, delay: int = 1):
        return _run_generate_feedback(job_id, guide_id, delay)
else:
    def generate_feedback(job_id: str, guide_id: int, delay: int = 1):
        return _run_generate_feedback(job_id, guide_id, delay)
