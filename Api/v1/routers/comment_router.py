from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from db.db import get_db
from db.models.comment_model import CommentModel
from db.models.guide_model import GuideModel
from db.schemas.comment_schema import CommentCreate, CommentOut
from core.security import get_current_user

router = APIRouter()

#  Listar comentarios de una guía
@router.get("/guide/{guide_id}", response_model=list[CommentOut])
def list_comments(guide_id: int, db: Session = Depends(get_db)):
    guide = db.query(GuideModel).filter(GuideModel.id == guide_id).first()
    if not guide:
        raise HTTPException(404, "Guide not found")

    comments = (
        db.query(CommentModel)
        .filter(CommentModel.guide_id == guide_id)
        .order_by(CommentModel.created_at.asc())
        .all()
    )
    return comments


# ============================================================
#  Crear comentario (usuario)
# ============================================================
@router.post("/guide/{guide_id}", response_model=CommentOut)
def create_comment(
    guide_id: int,
    payload: CommentCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    guide = db.query(GuideModel).filter(GuideModel.id == guide_id).first()
    if not guide:
        raise HTTPException(404, "Guide not found")

    comment = CommentModel(
        content=payload.content,
        user_id=current_user.id,
        guide_id=guide_id
    )

    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment


#  Obtener un comentario por ID
@router.get("/{comment_id}", response_model=CommentOut)
def get_comment(comment_id: int, db: Session = Depends(get_db)):
    comment = db.query(CommentModel).filter(CommentModel.id == comment_id).first()
    if not comment:
        raise HTTPException(404, "Comment not found")
    return comment

#  Editar comentario propio
@router.patch("/{comment_id}", response_model=CommentOut)
def update_comment(
    comment_id: int,
    payload: CommentCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    comment = db.query(CommentModel).filter(CommentModel.id == comment_id).first()

    if not comment:
        raise HTTPException(404, "Comment not found")

    # Solo el autor puede editar
    if comment.user_id != current_user.id:
        raise HTTPException(403, "You cannot edit this comment")

    comment.content = payload.content
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment

#  Eliminar comentario (usuario o admin)
@router.delete("/{comment_id}")
def delete_comment(
    comment_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    comment = db.query(CommentModel).filter(CommentModel.id == comment_id).first()

    if not comment:
        raise HTTPException(404, "Comment not found")

    # Usuario normal solo puede borrar su comentario
    if current_user.role.name != "admin" and comment.user_id != current_user.id:
        raise HTTPException(403, "You cannot delete this comment")

    db.delete(comment)
    db.commit()
    return {"deleted": True}
