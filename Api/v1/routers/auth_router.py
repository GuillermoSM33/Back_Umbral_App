from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from fastapi.security import OAuth2PasswordRequestForm

from db.db import get_db
from db.models.user_model import UserModel, RoleModel
from db.schemas.user_schema import UserCreate, UserOut, Token
from core.security import get_password_hash, verify_password, create_access_token

router = APIRouter()


@router.post("/register", response_model=UserOut)
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    # Check existing
    if db.query(UserModel).filter(
        (UserModel.email == user_in.email) | (UserModel.username == user_in.username)
    ).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with that email or username already exists"
        )

    # Ensure default role exists
    role = db.query(RoleModel).filter(RoleModel.name == "user").first()
    if not role:
        role = RoleModel(name="user", description="Default user role")
        db.add(role)
        db.commit()
        db.refresh(role)

    new_user = UserModel(
        username=user_in.username,
        email=user_in.email,
        password_hash=get_password_hash(user_in.password),
        role_id=role.id,
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    # Crear stats iniciales
    from db.models.stats_model import PlayerStats
    stats = PlayerStats(
        user_id=new_user.id,
        level=1,
        experience=0.0,
        victories=0,
        defeats=0,
        boss_defeated=False
    )
    db.add(stats)
    db.commit()

    return UserOut(
        id=new_user.id,
        username=new_user.username,
        email=new_user.email,
        role=role.name,
        created_at=new_user.created_at,
    )



@router.post("/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(UserModel).filter(UserModel.username == form_data.username).first()
    if not user:
        # Try email
        user = db.query(UserModel).filter(UserModel.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect username or password")

    role_name = None
    if user.role:
        role_name = user.role.name

    access_token = create_access_token({"sub": str(user.id), "role": role_name})
    return Token(access_token=access_token)
