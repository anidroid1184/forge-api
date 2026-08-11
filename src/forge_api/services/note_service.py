from sqlalchemy.orm import Session

from forge_api.models import Note, User
from forge_api.schemas.note import NoteCreate, NoteUpdate


def list_notes_for_user(db: Session, owner: User) -> list[Note]:
    return db.query(Note).filter(Note.owner_id == owner.id).order_by(Note.updated_at.desc()).all()


def get_note_for_user(db: Session, note_id: int, owner: User) -> Note | None:
    return (
        db.query(Note)
        .filter(Note.id == note_id, Note.owner_id == owner.id)
        .first()
    )


def create_note(db: Session, owner: User, payload: NoteCreate) -> Note:
    note = Note(title=payload.title, content=payload.content, owner_id=owner.id)
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


def update_note(db: Session, note: Note, payload: NoteUpdate) -> Note:
    if payload.title is not None:
        note.title = payload.title
    if payload.content is not None:
        note.content = payload.content
    db.commit()
    db.refresh(note)
    return note


def delete_note(db: Session, note: Note) -> None:
    db.delete(note)
    db.commit()
