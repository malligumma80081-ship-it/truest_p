from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.api import deps
from app.db.models import User
from app.schemas.user import UserOut
from app.schemas.common import ResponseBase

router = APIRouter()

@router.get("/me", response_model=ResponseBase[UserOut])
async def read_user_me(
    current_user: User = Depends(deps.get_current_user),
):
    """
    **Get details of currently logged-in user.**
    
    Returns the user profile associated with the provided Bearer token.
    """
    return ResponseBase(data=UserOut.from_orm(current_user))

from typing import List, Optional
@router.get("/", response_model=ResponseBase[List[UserOut]], dependencies=[Depends(deps.get_current_active_admin)])
async def get_users(
    db: Session = Depends(deps.get_db),
    skip: int = 0,
    limit: int = 100,
    username: Optional[str] = None,
    role: Optional[str] = None,
):
    """
    **List all users (Admin only).**
    """
    query = db.query(User)
    if username:
        query = query.filter(User.username.ilike(f"%{username}%"))
    if role:
        query = query.filter(User.role == role)
        
    users = query.offset(skip).limit(limit).all()
    return ResponseBase(data=users)
