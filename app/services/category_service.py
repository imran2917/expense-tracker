"""Business logic for expense category management."""

from sqlalchemy.orm import Session

from core.exceptions import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from models.category import Category
from repositories.category_repo import CategoryRepository
from schemas.category import CategoryRequestDto, CategoryResponseDto


class CategoryService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = CategoryRepository(db)

    @staticmethod
    def _clean_name(raw_name: str) -> str:
        name = raw_name.strip()
        if not name:
            raise BadRequestError("Category name cannot be empty")
        return name

    def _get_owned_or_404(self, category_id: int, user_id: int) -> Category:
        category = self.repo.get_by_id(category_id, user_id)
        if not category:
            raise NotFoundError("Category not found")
        return category

    def list_categories(self, user_id: int) -> list[dict]:
        return [
            CategoryResponseDto.model_validate(cat).model_dump()
            for cat in self.repo.list_by_user(user_id)
        ]

    def create_category(self, user_id: int, dto: CategoryRequestDto) -> dict:
        name = self._clean_name(dto.name)
        if self.repo.get_by_name(name, user_id):
            raise ConflictError("Category already exists")

        category = self.repo.create(name=name, user_id=user_id)
        self.db.commit()
        self.db.refresh(category)
        return CategoryResponseDto.model_validate(category).model_dump()

    def update_category(
        self, user_id: int, category_id: int, dto: CategoryRequestDto
    ) -> dict:
        category = self._get_owned_or_404(category_id, user_id)
        if category.is_default:
            raise ForbiddenError("Default categories cannot be edited")

        name = self._clean_name(dto.name)
        if self.repo.get_by_name(name, user_id, exclude_id=category_id):
            raise ConflictError("Category name already exists")

        category.name = name
        self.db.commit()
        self.db.refresh(category)
        return CategoryResponseDto.model_validate(category).model_dump()

    def delete_category(self, user_id: int, category_id: int) -> int:
        category = self._get_owned_or_404(category_id, user_id)
        if category.is_default:
            raise ForbiddenError("Default categories cannot be deleted")
        if self.repo.has_expenses(category_id, user_id):
            raise ConflictError(
                "Cannot delete category because expenses are assigned to it"
            )

        self.repo.delete(category)
        self.db.commit()
        return category_id
