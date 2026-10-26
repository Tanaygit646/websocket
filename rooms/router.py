from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from .roomManager import room_manager as RoomManager
from .schemas import RoomMessage
from auth.security import authenticate_websocket
from database.database import SessionLocal
from database.models import User

router = APIRouter()
room_manager = RoomManager()


@router.websocket("/ws/room/{room_id}")
async def room_chat(websocket: WebSocket, room_id: str):
    print("ROOM WEBSOCKET FUNCTION CALLED")

    token = websocket.query_params.get("token")
    print("Token exists:", bool(token))

    if not token:
        await websocket.close(code=1008)
        return

    user_id = await authenticate_websocket(websocket, token)
    print("Authenticated user ID:", user_id)

    if user_id is None:
        return

    # Fetch the user using a short-lived database session.
    db = SessionLocal()
    try:
        db_user = db.query(User).filter(User.id == user_id).first()

        if db_user is None:
            await websocket.close(code=1008)
            return

        username = db_user.username
    finally:
        db.close()

    # Accept the connection only after authentication succeeds.
    await websocket.accept()

    joined = await room_manager.join_room(room_id, username, websocket)

    if not joined:
        await websocket.close(code=1008)
        return

    await room_manager.broadcast_room(
        room_id,
        {
            "type": "system",
            "message": f"🟢 {username} has joined '{room_id}'",
        },
    )

    try:
        while True:
            data = await websocket.receive_json()

            try:
                message = RoomMessage(**data)
            except Exception as exc:
                print(f"Invalid room message: {exc}")
                await websocket.send_json(
                    {
                        "type": "error",
                        "message": "Invalid message format",
                    }
                )
                continue

            await room_manager.broadcast_room(
                room_id,
                {
                    "type": "message",
                    "from": username,
                    "content": message.message,
                },
            )

    except WebSocketDisconnect:
        room_manager.leave_room(room_id, username, websocket)

        await room_manager.broadcast_room(
            room_id,
            {
                "type": "system",
                "message": f"🔴 {username} has left '{room_id}'",
            },
        )