from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from forge_api.config import get_settings
from forge_api.core.rate_limit import limiter
from forge_api.core.security import create_access_token
from forge_api.database import get_db
from forge_api.schemas.user import Token, UserCreate, UserLogin, UserRead
from forge_api.services import user_service

router = APIRouter(prefix="/auth", tags=["auth"])


def auth_rate_limit() -> str:
    return get_settings().rate_limit_auth


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
@limiter.limit(auth_rate_limit)
def register(request: Request, payload: UserCreate, db: Session = Depends(get_db)) -> UserRead:
    existing = user_service.get_user_by_email(db, payload.email)
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )
    user = user_service.create_user(db, payload)
    return UserRead.model_validate(user)


@router.post("/login", response_model=Token)
@limiter.limit(auth_rate_limit)
def login(request: Request, payload: UserLogin, db: Session = Depends(get_db)) -> Token:
    user = user_service.authenticate_user(db, payload.email, payload.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = create_access_token(subject=user.email)
    return Token(access_token=token)
