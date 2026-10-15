from fastapi import HTTPException,APIRouter,Depends
from sqlalchemy.orm import Session
from database.database import get_db
from database.models import User,FriendRequest
from auth.dependencies import get_current_user

router = APIRouter(prefix="/friends",tags=["Friends"])

@router.post("/requests/{receiver_id}")
def send_friend_request(receiver_id:int , db:Session=Depends(get_db),current_user:User = Depends(get_current_user)):
    if receiver_id==current_user.id:
        raise HTTPException(
            status_code=400,
            detail="You cannot send request to yourself"
        )
    receiver = db.query(User).filter(User.id==receiver_id).first()
    if receiver is None:
        raise HTTPException(
            status_code=400,
            detail="User not found"
        )

    existing_request = (
        db.query(FriendRequest).
        filter(
        (
            (FriendRequest.sender_id==current_user.id)
            & (FriendRequest.receiver_id==receiver_id)
        ) |
        (
            (FriendRequest.sender_id ==receiver_id)
            & (FriendRequest.receiver_id ==current_user.id)
        )).first()
    )
    if existing_request:
        if existing_request.status == "accepted":
            raise HTTPException(
                status_code=400,
                detail="User already in friend request"
            )
        if existing_request.status == "pending":
            raise HTTPException(
                status_code=400,
                detail="A pending friend request"
            )
        raise HTTPException(
            status_code=400,
            detail="A previous request exists; handle it before sending another"
        )
    request = FriendRequest(
        sender_id = current_user.id,
        receiver_id = receiver_id,
        status = "pending"
    )
    db.add(request)
    db.commit()
    db.refresh(request)

    return{
        "message":"Friend request sent successfully",
        "requst_id":request.id,
        "sender_id":request.sender_id,
        "receiver_id":request.receiver_id,
        "status":request.status
    }