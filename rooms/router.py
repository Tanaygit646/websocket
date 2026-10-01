from .roomManager import room_manager
from fastapi import APIRouter,WebSocket,WebSocketDisconnect
from .schemas import RoomMessage

router = APIRouter()
room_manager = room_manager()

@router.websocket("/ws/room/{room_id}/{client_id}")
async def room_chat(websocket: WebSocket, room_id: str, client_id: str):
    await websocket.accept()
    if not await room_manager.join_room(room_id, client_id, websocket):
        return
    await room_manager.broadcast_room(room_id, f"🟢 {client_id} has joined '{room_id}'")

    try:
        while True:
            data = await websocket.receive_json()
            message = RoomMessage(**data)
            await room_manager.broadcast_room(room_id, f"{client_id}: {message}")
    except WebSocketDisconnect:
        room_manager.leave_room(room_id, client_id)
        await room_manager.broadcast_room(room_id, f"🔴 {client_id} has left '{room_id}'")
