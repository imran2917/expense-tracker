"""Business logic for authentication, signup, profile, and passwords."""

from sqlalchemy.orm import Session

from core.config import DEFAULT_CATEGORIES
from core.exceptions import BadRequestError, ConflictError, UnauthorizedError
from core.security import create_access_token, hash_password, verify_password
from models.user import User
from repositories.category_repo import CategoryRepository
from repositories.user_repo import UserRepository
from schemas.auth import LoginRequest, LoginResponse
from schemas.user import (
    UserChangePasswordDto,
    UserCreateDto,
    UserLoginDto,
    UserResponseDto,
    UserUpdateDto,
)


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)
        self.categories = CategoryRepository(db)

    def signup(self, dto: UserCreateDto) -> UserResponseDto:
        email = dto.email.strip().lower()
        username = dto.username.strip()

        if self.users.get_by_email(email):
            raise BadRequestError("User with this email already exists")
        if self.users.get_by_username(username):
            raise BadRequestError("User with this username already exists")

        user = User(
            name=dto.name.strip(),
            username=username,
            email=email,
            hashed_password=hash_password(dto.password),
        )
        self.users.add(user)
        self.db.flush()
        self.categories.bulk_create_defaults(user.id, DEFAULT_CATEGORIES)
        self.db.commit()
        self.db.refresh(user)
        return UserResponseDto.model_validate(user)

    def _authenticate(self, email: str, password: str) -> User:
        user = self.users.get_by_email(email)
        if not user or not verify_password(password, user.hashed_password):
            raise UnauthorizedError("Invalid email or password")
        return user

    def login_with_token(self, dto: LoginRequest) -> LoginResponse:
        user = self._authenticate(dto.email, dto.password)
        token = create_access_token({"user_id": user.id, "email": user.email})
        return LoginResponse(
            access_token=token,
            user=UserResponseDto.model_validate(user),
        )

    def login_legacy(self, dto: UserLoginDto) -> UserResponseDto:
        user = self._authenticate(dto.email, dto.password)
        return UserResponseDto.model_validate(user)

    def update_profile(self, user: User, dto: UserUpdateDto) -> UserResponseDto:
        email = dto.email.strip().lower()
        if self.users.email_taken_by_other(email, exclude_user_id=user.id):
            raise ConflictError("Email already registered to another user")

        user.name = dto.name.strip()
        user.email = email
        self.db.commit()
        self.db.refresh(user)
        return UserResponseDto.model_validate(user)

    def change_password(self, user: User, dto: UserChangePasswordDto) -> None:
        if not verify_password(dto.current_password, user.hashed_password):
            raise BadRequestError("Current password is incorrect")
        if dto.current_password == dto.new_password:
            raise BadRequestError("New password must be different from current password")

        user.hashed_password = hash_password(dto.new_password)
        self.db.commit()
