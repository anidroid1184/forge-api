from sqlalchemy.orm import Session

from forge_api.models import User
from forge_api.schemas.user import UserCreate


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.query(User).filter(User.email == email).first()


def create_user(db: Session, payload: UserCreate) -> User:
    from forge_api.core.security import hash_password

    user = User(email=payload.email.lower(), hashed_password=hash_password(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> User | None:
    from forge_api.core.security import verify_password

    user = get_user_by_email(db, email.lower())
    if user is None:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user
