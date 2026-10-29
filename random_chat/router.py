# random_chat/router.py

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from .randomChatManager import random_match
from .schemas import RandomMessage

from auth.security import authenticate_websocket
from database.database import SessionLocal
from database.models import User
from chat.online_manager import online_manager

router = APIRouter()


@router.websocket("/ws/random")
async def random_chat(websocket: WebSocket):
    token = websocket.query_params.get("token")

    if not token:
        await websocket.close(code=1008)
        return

    user_id = await authenticate_websocket(websocket, token)

    if user_id is None:
        return

    db = SessionLocal()

    try:
        user = db.query(User).filter(User.id == user_id).first()

        if user is None:
            await websocket.close(code=1008)
            return

        username = user.username

    finally:
        db.close()

    await random_match.connect_and_match(
        websocket=websocket,
        user_id=user_id,
        username=username,
    )
    online_manager.register(user_id, websocket)

    try:
        while True:
            data = await websocket.receive_json()

            try:
                message = RandomMessage(**data)
            except Exception:
                await websocket.send_json({
                    "type": "error",
                    "message": "Invalid message format.",
                })
                continue

            await random_match.relay(user_id, message)

    except WebSocketDisconnect:
        pass
    finally:
        await random_match.disconnect(user_id, websocket)
        online_manager.disconnect(user_id, websocket)