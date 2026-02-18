from datetime import timedelta
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core import security
from app.core.config import settings
from app.db.session import get_db
from app.db.models import User
from app.schemas.user import UserCreate, UserOut, UserLogin
from app.schemas.common import ResponseBase, Token

router = APIRouter()

@router.post("/register", response_model=ResponseBase[UserOut], status_code=status.HTTP_201_CREATED)
async def register(user_in: UserCreate, db: Session = Depends(get_db)):
    """
    **Register a new user.**

    This endpoint:
    * Validates unique email and username.
    * Hashes the password securely.
    * Assigns default role (Client) if not specified.
    """
    user = db.query(User).filter(
        (User.email == user_in.email) | (User.username == user_in.username)
    ).first()
    if user:
        raise HTTPException(
            status_code=400,
            detail="User with this email or username already exists.",
        )
    
    db_user = User(
        email=user_in.email,
        username=user_in.username,
        hashed_password=security.get_password_hash(user_in.password),
        role=user_in.role,
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    return ResponseBase(
        message="User registered successfully",
        data=db_user
    )

@router.post("/login/access-token", response_model=Token)
async def login_access_token(
    db: Session = Depends(get_db), form_data: OAuth2PasswordRequestForm = Depends()
) -> Any:
    """
    **OAuth2 compatible token login.**
    
    Get an access token for future requests. 
    *This is the endpoint used by the "Authorize" button in Swagger.*
    """
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not security.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    return {
        "access_token": security.create_access_token(
            user.id, expires_delta=access_token_expires
        ),
        "token_type": "bearer",
    }

@router.post("/login", response_model=ResponseBase[Token])
async def login(login_data: UserLogin, db: Session = Depends(get_db)):
    """
    **Standard JSON login.**
    
    Verifies credentials and returns a Bearer token in a standardized JSON format.
    """
    user = db.query(User).filter(User.username == login_data.username).first()
    if not user or not security.verify_password(login_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
        )
    
    access_token = security.create_access_token(user.id)
    return ResponseBase(
        message="Login successful",
        data=Token(access_token=access_token, token_type="bearer")
    )
