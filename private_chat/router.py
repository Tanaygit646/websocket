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
    #Get the JWT token from the WebSocket URL.
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=1008)
        return
    #Authenticate the user.
    user_id = await authenticate_websocket(websocket, token)
    if user_id is None:
        return
    #Register this user's WebSocket connection.
    await private_connection_manager.connect(user_id, websocket)
    try:
        while True:
            #Receive a JSON message from the client.
            data = await websocket.receive_json()
            # Validate the recipient ID.
            try:
                receiver_id = int(data.get("receiver_id"))
            except (ValueError, TypeError, AttributeError):
                await websocket.send_json({
                    "type": "error",
                    "message": "receiver_id must be a valid integer",
                })
                continue
            #Validate the message content.
            content = data.get("content")
            if not isinstance(content, str) or not content.strip():
                await websocket.send_json({
                    "type": "error",
                    "message": "Message content cannot be empty",
                })
                continue
            content = content.strip()
            if len(content) > 5000:
                await websocket.send_json({
                    "type": "error",
                    "message": "Message cannot exceed 5000 characters",
                })
                continue
            if receiver_id == user_id:
                await websocket.send_json({
                    "type": "error",
                    "message": "You cannot message yourself",
                })
                continue
            #Open a database session for this message.
            db = sessionlocal()
            try:
                #Verify that the recipient exists.
                receiver = (
                    db.query(User)
                    .filter(User.id == receiver_id)
                    .first()
                )

                if receiver is None:
                    await websocket.send_json({
                        "type": "error",
                        "message": "Recipient not found",
                    })
                    continue

                # Verify that both users are accepted friends.
                if not are_friends(db, user_id, receiver_id):
                    await websocket.send_json({
                        "type": "error",
                        "message": "You can message only accepted friends",
                    })
                    continue

                # 6. Save the message in PostgreSQL.
                new_message = PrivateMessage(
                    sender_id=user_id,
                    receiver_id=receiver_id,
                    content=content,
                    created_at=datetime.utcnow(),
                )

                db.add(new_message)
                db.commit()
                db.refresh(new_message)

                # Prepare the message payload.
                message_payload = {
                    "type": "private_message",
                    "id": new_message.id,
                    "sender_id": user_id,
                    "receiver_id": receiver_id,
                    "content": new_message.content,
                    "created_at": new_message.created_at.isoformat(),
                }

            except Exception:
                db.rollback()
                raise

            finally:
                db.close()

            #Deliver the saved message to the recipient if online.
            delivered = await private_connection_manager.send_personal_message(
                receiver_id,
                message_payload,
            )

            #Tell the sender that the message was saved.
            await websocket.send_json({
                "type": "message_saved",
                "message": message_payload,
                "delivered": delivered,
            })

    except WebSocketDisconnect:
        pass

    finally:
        #Remove this connection when the user disconnects.
        private_connection_manager.disconnect(user_id, websocket)