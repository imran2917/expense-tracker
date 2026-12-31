"""Database queries for User entities."""

from sqlalchemy import func
from sqlalchemy.orm import Session

from models.user import User


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: int) -> User | None:
        return self.db.query(User).filter(User.id == user_id).first()

    def get_by_email(self, email: str) -> User | None:
        return (
            self.db.query(User)
            .filter(func.lower(User.email) == email.strip().lower())
            .first()
        )

    def get_by_username(self, username: str) -> User | None:
        return (
            self.db.query(User)
            .filter(func.lower(User.username) == username.strip().lower())
            .first()
        )

    def email_taken_by_other(self, email: str, exclude_user_id: int) -> bool:
        return (
            self.db.query(User.id)
            .filter(
                func.lower(User.email) == email.strip().lower(),
                User.id != exclude_user_id,
            )
            .first()
            is not None
        )

    def add(self, user: User) -> User:
        self.db.add(user)
        return user
