from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from websocket.connection_manager import ConnectionManager
from websocket.message_handler import MessageHandler

router = APIRouter()

manager = ConnectionManager()
message_handler = MessageHandler(manager)


@router.websocket("/ws/{client_id}")
async def websocket_connection(
    websocket: WebSocket,
    client_id: str
):
    success = await manager.connect(websocket, client_id)

    if not success:
        return

    try:
        while True:
            message = await websocket.receive_text()
            await message_handler.handle(client_id, message)

    except WebSocketDisconnect:
        manager.disconnect(client_id)