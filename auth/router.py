from fastapi import APIRouter,Depends
from sqlalchemy.orm import Session

from database.database import get_db
from database.models import User
from .schemas import UserCreate
from .security import hash_password

router = APIRouter(prefix="/auth",tags=["Authentication"])

@router.post("/register")
def register(user:UserCreate,db:Session=Depends(get_db)):
    hashed_password = hash_password(user.password)

    new_user=User(
        username=user.username,
        email=user.email,
        password_hash=hashed_password
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {
        "message": "User registered successfully",
        "username": new_user.username,
        "email": new_user.email
    }