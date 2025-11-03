from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from db.db import get_db
from db.models.guide_model import GuideModel
from db.models.comment_model import CommentModel
from db.models.subscription_model import SubscriptionModel
from db.models.notification_model import NotificationModel
from db.models.guide_version import GuideVersion
from db.schemas.guide_schema import GuideOut, CommentCreate, CommentOut, GuideCreate, GuideUpdate
from db.schemas.guide_schema import PreviewRequest, PreviewResponse, GuideVersionOut
from core.security import get_current_user
from core.jobs import create_job_db, set_job_status_db, get_job_db
from core.ai import generate_feedback_or_fallback
import time

# try to import celery tasks; if not present we'll fallback to BackgroundTasks
try:
	from tasks.generate_guide_task import generate_guides as celery_generate_guides
except Exception:
	celery_generate_guides = None

try:
	from tasks.generate_feedback_task import generate_feedback as celery_generate_feedback
except Exception:
	celery_generate_feedback = None

router = APIRouter()


@router.get("/", response_model=list[GuideOut])
def list_guides(limit: int = 20, offset: int = 0, db: Session = Depends(get_db)):
	guides = db.query(GuideModel).order_by(GuideModel.created_at.desc()).offset(offset).limit(limit).all()
	return guides


@router.post("/", response_model=GuideOut)
def create_guide(payload: GuideCreate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
	g = GuideModel(title=payload.title, content=payload.content, author_id=current_user.id)
	db.add(g)
	db.commit()
	db.refresh(g)
	return g


@router.patch("/{guide_id}", response_model=GuideOut)
def update_guide(guide_id: int, payload: GuideUpdate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
	g = db.query(GuideModel).filter(GuideModel.id == guide_id).first()
	if not g:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Guide not found")
	if payload.title is not None:
		g.title = payload.title
	if payload.content is not None:
		g.content = payload.content
	db.add(g)
	db.commit()
	db.refresh(g)
	return g


@router.post("/{guide_id}/comments", response_model=CommentOut)
def add_comment(guide_id: int, payload: CommentCreate, db: Session = Depends(get_db), current_user=Depends(get_current_user), background_tasks: BackgroundTasks = None):
	guide = db.query(GuideModel).filter(GuideModel.id == guide_id).first()
	if not guide:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Guide not found")
	comment = CommentModel(content=payload.content, user_id=current_user.id, guide_id=guide_id)
	db.add(comment)
	db.commit()
	db.refresh(comment)

	# enqueue feedback job for this guide (use DB-backed job + Celery/BackgroundTasks)
	from core.jobs import create_job_db
	job_id = create_job_db("generate_feedback", db=db)

	# If Celery task available enqueue, otherwise use BackgroundTasks fallback
	if celery_generate_feedback is not None:
		try:
			if hasattr(celery_generate_feedback, "apply_async"):
				celery_generate_feedback.apply_async(args=[job_id, guide_id, 1], countdown=1)
			elif hasattr(celery_generate_feedback, "delay"):
				celery_generate_feedback.delay(job_id, guide_id, 1)
			else:
				# fallback to running the callable in background task
				if background_tasks is not None:
					background_tasks.add_task(celery_generate_feedback, job_id, guide_id, 1)
				else:
					# synchronous fallback (best-effort)
					celery_generate_feedback(job_id, guide_id, 1)
		except Exception:
			# If enqueue fails, set job failed
			from core.jobs import set_job_status_db
			set_job_status_db(job_id, "failed", result={"error": "enqueue failed"}, db=db)
	else:
		# no celery task available; attempt background task
		if background_tasks is not None:
			# import the task callable and schedule it
			from tasks.generate_feedback_task import generate_feedback as _gf
			background_tasks.add_task(_gf, job_id, guide_id, 1)
		else:
			# last resort: run inline (may block)
			from tasks.generate_feedback_task import generate_feedback as _gf
			_gf(job_id, guide_id, 1)

	return comment


@router.post("/{guide_id}/subscribe")
def subscribe_guide(guide_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
	g = db.query(GuideModel).filter(GuideModel.id == guide_id).first()
	if not g:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Guide not found")
	# check existing subscription
	exists = db.query(SubscriptionModel).filter(SubscriptionModel.guide_id == guide_id, SubscriptionModel.user_id == current_user.id).first()
	if exists:
		return {"subscribed": True}
	sub = SubscriptionModel(guide_id=guide_id, user_id=current_user.id)
	db.add(sub)
	db.commit()
	db.refresh(sub)
	return {"subscribed": True, "id": sub.id}


@router.post("/{guide_id}/unsubscribe")
def unsubscribe_guide(guide_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
	s = db.query(SubscriptionModel).filter(SubscriptionModel.guide_id == guide_id, SubscriptionModel.user_id == current_user.id).first()
	if not s:
		return {"subscribed": False}
	db.delete(s)
	db.commit()
	return {"subscribed": False}


def _generate_job(job_id: str, delay: int = 1):
	from db.db import SessionLocal
	db = None
	try:
		db = SessionLocal()
	except Exception:
		db = None
	set_job_status_db(job_id, "running", db=db)
	time.sleep(delay)
	if db is not None:
		guides = db.query(GuideModel).all()
		for g in guides:
			comments = db.query(CommentModel).filter(CommentModel.guide_id == g.id).all()
			if comments:
				summary = "\n\n---\nSummary of comments:\n" + "\n".join([c.content for c in comments])
				g.content = g.content + summary
				db.add(g)
		db.commit()
		db.close()
	set_job_status_db(job_id, "completed", result={"message": "guides generated"}, db=db)


@router.post("/generate")
def generate_guides(background_tasks: BackgroundTasks, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
	job_id = create_job_db("guide_generation", db=db)

	# If Celery is available and configured, enqueue as a Celery task. Otherwise use BackgroundTasks fallback.
	if celery_generate_guides is not None:
		try:
			# If this is a Celery task object it will have `delay` or `apply_async`.
			if hasattr(celery_generate_guides, "apply_async"):
				celery_generate_guides.apply_async(args=[job_id, 1], countdown=1)
			elif hasattr(celery_generate_guides, "delay"):
				celery_generate_guides.delay(job_id, 1)
			else:
				# call the fallback synchronous function in a background task
				background_tasks.add_task(celery_generate_guides, job_id, 1)
		except Exception:
			# if enqueue fails for any reason, fallback to background task
			background_tasks.add_task(_generate_job, job_id, 1)
	else:
		background_tasks.add_task(_generate_job, job_id, 1)

	return {"job_id": job_id, "status_url": f"/api/v1/guides/jobs/{job_id}"}


@router.get("/jobs/{job_id}")
def get_job_status(job_id: str):
	job = get_job_db(job_id)
	if not job:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
	return {"id": job.id, "status": job.status, "result": job.result}


@router.post("/{guide_id}/preview")
def preview_guide(guide_id: int, payload: PreviewRequest, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
	"""Generate a preview of improved guide content using AI (does not persist)."""
	g = db.query(GuideModel).filter(GuideModel.id == guide_id).first()
	if not g:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Guide not found")
	comments = [c.content for c in db.query(CommentModel).filter(CommentModel.guide_id == guide_id).all()]
	feedback = generate_feedback_or_fallback(g.content or "", comments, tone=payload.tone, level=payload.level)
	return {"summary": feedback.get("summary"), "tips": feedback.get("tips"), "improved_content": feedback.get("improved_content")}


@router.post("/{guide_id}/versions")
def create_guide_version(guide_id: int, apply: bool = False, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
	"""Create a new GuideVersion from current guide content. If apply=True, also update the guide content."""
	g = db.query(GuideModel).filter(GuideModel.id == guide_id).first()
	if not g:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Guide not found")
	v = GuideVersion(guide_id=guide_id, title=g.title, content=g.content, author_id=current_user.id)
	db.add(v)
	if apply:
		g.content = v.content
		db.add(g)
	db.commit()
	db.refresh(v)
	return {"id": v.id, "guide_id": v.guide_id, "title": v.title, "content": v.content, "created_at": v.created_at}


@router.get("/{guide_id}/versions", response_model=list[GuideVersionOut])
def list_guide_versions(guide_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
	g = db.query(GuideModel).filter(GuideModel.id == guide_id).first()
	if not g:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Guide not found")
	versions = db.query(GuideVersion).filter(GuideVersion.guide_id == guide_id).order_by(GuideVersion.created_at.desc()).all()
	return versions


@router.get("/{guide_id}/versions/{version_id}")
def get_guide_version(guide_id: int, version_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
	v = db.query(GuideVersion).filter(GuideVersion.id == version_id, GuideVersion.guide_id == guide_id).first()
	if not v:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Version not found")
	return {"id": v.id, "guide_id": v.guide_id, "title": v.title, "content": v.content, "created_at": v.created_at}


@router.post("/{guide_id}/versions/{version_id}/revert")
def revert_guide_version(guide_id: int, version_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
	g = db.query(GuideModel).filter(GuideModel.id == guide_id).first()
	if not g:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Guide not found")
	v = db.query(GuideVersion).filter(GuideVersion.id == version_id, GuideVersion.guide_id == guide_id).first()
	if not v:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Version not found")
	# snapshot current content as a new version before revert
	old = GuideVersion(guide_id=guide_id, title=g.title, content=g.content, author_id=current_user.id)
	db.add(old)
	# apply version content
	g.content = v.content
	db.add(g)
	db.commit()
	db.refresh(g)
	return {"id": g.id, "title": g.title, "content": g.content}
