from fastapi import APIRouter, Depends, HTTPException, status 
from sqlalchemy.orm import Session

from core.dependencies import get_current_user
from core.db import get_db
from models.user import User
from models.category import Category
from schemas.user import UserCreateDto, UserLoginDto, UserResponseDto, UserUpdateDto, UserChangePasswordDto
from schemas.api_response import ApiResponse
from core.security import hash_password, verify_password

user_router = APIRouter(
    prefix = "/user",
    tags = ["user"]
)

#CreateUser Endpoint
@user_router.post(
    "/signup",
    response_model=ApiResponse,
    status_code=status.HTTP_201_CREATED
)
def register_user(
    user_request: UserCreateDto,
    db: Session = Depends(get_db)
):

    # Check existing email
    existing_user_by_email = db.query(User).filter(
        User.email == user_request.email
    ).first()

    if existing_user_by_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already existed"
        )

    # Check existing username
    existing_user_by_username = db.query(User).filter(
        User.username == user_request.username
    ).first()

    if existing_user_by_username:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with username already exists"
        )

    # Hash password
    secure_hashed_password = hash_password(user_request.password)

    # Create user
    new_user_model = User(
        name=user_request.name,
        username=user_request.username,
        email=user_request.email,
        hashed_password=secure_hashed_password
    )

    db.add(new_user_model)

    # Generate user ID without committing
    db.flush()

    # Default categories
    default_categories = [
        "Food",
        "Transport",
        "Shopping",
        "Bills",
        "Health",
        "Education",
        "Entertainment",
        "Other"
    ]

    # Create categories for this user
    for category_name in default_categories:
        new_category = Category(
            name=category_name,
            user_id=new_user_model.id,
            is_default=True
        )

        db.add(new_category)

    # Save user and categories together
    db.commit()
    db.refresh(new_user_model)

    # Prepare response
    user_response_dto = UserResponseDto.model_validate(
        new_user_model
    )

    return ApiResponse(
        status="Success",
        message="User Created Successfully",
        data={
            "user": user_response_dto.model_dump()
        }
    )


# Loging Endpoing 

@user_router.post("/login", response_model = ApiResponse, status_code = status.HTTP_200_OK)
def login_user(login_request : UserLoginDto, db : Session = Depends(get_db)):

    #find the user with email 
    user_model = db.query(User).filter(User.email == login_request.email).first()

    #exception 
    if not user_model:
        raise HTTPException(
            status_code = status.HTTP_401_UNAUTHORIZED,
            detail = "Invalid Email or Password"
        )

    # check the password valid or not
    is_password_valid = verify_password(login_request.password, user_model.hashed_password)

    if not is_password_valid:
        raise HTTPException(
            status_code = status.HTTP_401_UNAUTHORIZED,
            detail = "Unauthorized Password or Invalid Password"
        )


    user_response_dto = UserResponseDto.model_validate(user_model)

    return ApiResponse(
        status = "Success",
        message = "Loging Successful",
        data = {
            "user": user_response_dto.model_dump()
        }
    )

# Get user by id 

# Get Current User Profile

@user_router.get("/me", response_model=ApiResponse, status_code=status.HTTP_200_OK)
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    user_response_dto = UserResponseDto.model_validate(current_user)

    return ApiResponse(
        status="Success",
        message="Profile Retrieved Successfully",
        data={
            "user": user_response_dto.model_dump()
        }
    )
    




# Update Current User Profile

@user_router.put("/me", response_model=ApiResponse, status_code=status.HTTP_200_OK)
def update_my_profile(
    user_request: UserUpdateDto,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    # Check if the email is already used by another user
    existing_user = db.query(User).filter(
        User.email == user_request.email,
        User.id != current_user.id
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered to another user"
        )

    # Update the current user's information
    current_user.name = user_request.name
    current_user.email = user_request.email

    # Save changes to database
    db.commit()
    db.refresh(current_user)

    # Convert updated user into response DTO
    user_response_dto = UserResponseDto.model_validate(current_user)

    return ApiResponse(
        status="Success",
        message="Profile Updated Successfully",
        data={
            "user": user_response_dto.model_dump()
        }
    )


@user_router.put("/change-password", response_model=ApiResponse, status_code=status.HTTP_200_OK)
def change_password(
    password_request: UserChangePasswordDto,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    is_current_password_valid = verify_password(
        password_request.current_password,
        current_user.hashed_password
    )

    if not is_current_password_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect"
        )

    if password_request.current_password == password_request.new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be different from current password"
        )

    new_hashed_password = hash_password(password_request.new_password)

    current_user.hashed_password = new_hashed_password

    db.commit()
    db.refresh(current_user)

    return ApiResponse(
        status="Success",
        message="Password Updated Successfully",
        data={}
    )