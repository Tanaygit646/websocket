from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database.database import get_db
from database.models import User, FriendRequest, PrivateMessage
from auth.dependencies import get_current_user
import logging

from fastapi import WebSocket, WebSocketDisconnect
from database.models import User
from database.database import sessionlocal
from auth.security import authenticate_websocket

from private_chat.connection_manager import private_connection_manager

router = APIRouter(prefix="/private",tags=["Private Chat"])

class MessageCreate(BaseModel):
    receiver_id:int
    content:str= Field(min_length=1 , max_length=5000)
def are_friends(db: Session, user_id: int, friend_id: int) -> bool:
    friendship = (
        db.query(FriendRequest)
        .filter(
            (
                (
                    (FriendRequest.sender_id == user_id)
                    & (FriendRequest.receiver_id == friend_id)
                )
                |
                (
                    (FriendRequest.sender_id == friend_id)
                    & (FriendRequest.receiver_id == user_id)
                )
            ),
            FriendRequest.status == "accepted",
        )
        .first()
    )

    return friendship is not None

@router.post("/messages")
def send_private_message(message:MessageCreate,db:Session=Depends(get_db),current_user:User=Depends(get_current_user)):
    if current_user.id==message.receiver_id:
        raise HTTPException(
            status_code=400,
            detail="You cannot send message your self"
        )
    receiver = db.query(User).filter(User.id==message.receiver_id).first()

    if not receiver:
        raise HTTPException(
            status_code=404,
            detail="REceiver not found"
        )

    friendship = (
        db.query(FriendRequest)
        .filter(
            (
                (
                    (FriendRequest.sender_id == current_user.id)
                    & (FriendRequest.receiver_id == message.receiver_id)
                )
                |
                (
                    (FriendRequest.sender_id == message.receiver_id)
                    & (FriendRequest.receiver_id == current_user.id)
                )
            ),
            FriendRequest.status == "accepted",
        )
        .first()
    )

    if not friendship:
        raise HTTPException(
            status_code=403,
            detail="You can message only friends"
        )
    new_message=PrivateMessage(
        sender_id=current_user.id,
        receiver_id=message.receiver_id,
        content=message.content.strip(),
        created_at=datetime.utcnow()
    )

    if not new_message:
        raise HTTPException(
            status_code=422,
            detail="Message cannot be empty"
        )
    db.add(new_message)
    db.commit()
    db.refresh(new_message)

    return{
        "id":new_message.id,
        "sender_id":new_message.sender_id,
        "receiver_id":new_message.receiver_id,
        "content":new_message.content,
        "created_at":new_message.created_at
    }

@router.get("/messages/{friend_id}")
def get_private_messages(
    friend_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # 1. Prevent retrieving your own conversation
    if current_user.id == friend_id:
        raise HTTPException(
            status_code=400,
            detail="You cannot retrieve a conversation with yourself"
        )

    # 2. Check whether the friend exists
    friend = db.query(User).filter(
        User.id == friend_id
    ).first()

    if not friend:
        raise HTTPException(
            status_code=404,
            detail="Friend not found"
        )

    # 3. Verify that both users are accepted friends
    friendship = (
        db.query(FriendRequest)
        .filter(
            (
                (
                    (FriendRequest.sender_id == current_user.id)
                    & (FriendRequest.receiver_id == friend_id)
                )
                |
                (
                    (FriendRequest.sender_id == friend_id)
                    & (FriendRequest.receiver_id == current_user.id)
                )
            ),
            FriendRequest.status == "accepted",
        )
        .first()
    )

    if not friendship:
        raise HTTPException(
            status_code=403,
            detail="You can view messages only with accepted friends"
        )

    # 4. Retrieve messages in both directions
    messages = (
        db.query(PrivateMessage)
        .filter(
            (
                (
                    (PrivateMessage.sender_id == current_user.id)
                    & (PrivateMessage.receiver_id == friend_id)
                )
                |
                (
                    (PrivateMessage.sender_id == friend_id)
                    & (PrivateMessage.receiver_id == current_user.id)
                )
            )
        )
        .order_by(PrivateMessage.created_at.asc(), PrivateMessage.id.asc())
        .all()
    )

    # 5. Return conversation history
    return [
        {
            "id": message.id,
            "sender_id": message.sender_id,
            "receiver_id": message.receiver_id,
            "content": message.content,
            "created_at": message.created_at,
        }
        for message in messages
    ]

logger = logging.getLogger(__name__)
@router.websocket("/ws/private")
async def private_chat_websocket(websocket: WebSocket):
    token = websocket.query_params.get("token")

    if not token:
        await websocket.close(code=1008)
        return

    user_id = authenticate_private_user(token)

    if user_id is None:
        await websocket.close(code=1008)
        return

    await private_connection_manager.connect(user_id, websocket)

    try:
        while True:
            data = await websocket.receive_json()
            await websocket.send_json({
                "type": "ack",
                "message": "Message received by server",
                "data": data,
            })

    except WebSocketDisconnect:
        pass

    finally:
        private_connection_manager.disconnect(user_id, websocket)