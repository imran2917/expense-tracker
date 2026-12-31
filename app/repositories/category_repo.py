"""Database queries for Category entities."""

from sqlalchemy import func
from sqlalchemy.orm import Session

from models.category import Category
from models.expense import Expense


class CategoryRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_by_user(self, user_id: int) -> list[Category]:
        return (
            self.db.query(Category)
            .filter(Category.user_id == user_id)
            .order_by(Category.is_default.desc(), Category.name.asc())
            .all()
        )

    def get_by_id(self, category_id: int, user_id: int) -> Category | None:
        return (
            self.db.query(Category)
            .filter(Category.id == category_id, Category.user_id == user_id)
            .first()
        )

    def get_by_name(
        self, name: str, user_id: int, exclude_id: int | None = None
    ) -> Category | None:
        query = self.db.query(Category).filter(
            func.lower(Category.name) == name.strip().lower(),
            Category.user_id == user_id,
        )
        if exclude_id is not None:
            query = query.filter(Category.id != exclude_id)
        return query.first()

    def has_expenses(self, category_id: int, user_id: int) -> bool:
        return (
            self.db.query(Expense.id)
            .filter(Expense.category_id == category_id, Expense.user_id == user_id)
            .first()
            is not None
        )

    def create(self, name: str, user_id: int, is_default: bool = False) -> Category:
        category = Category(name=name, user_id=user_id, is_default=is_default)
        self.db.add(category)
        return category

    def bulk_create_defaults(self, user_id: int, names: tuple[str, ...]) -> None:
        self.db.add_all(
            [Category(name=name, user_id=user_id, is_default=True) for name in names]
        )

    def delete(self, category: Category) -> None:
        self.db.delete(category)
