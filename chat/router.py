from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from chat.connection_manager import ConnectionManager
from chat.message_handler import MessageHandler
from auth.security import authenticate_websocket


router = APIRouter()

manager = ConnectionManager()
message_handler = MessageHandler(manager)


@router.websocket("/ws/{client_id}")
async def websocket_connection(
    websocket: WebSocket,
    client_id: str
):
    # Get JWT from query parameter
    token = websocket.query_params.get("token")

    if not token:
        await websocket.close(code=1008)
        return

    # Verify JWT
    user_id = await authenticate_websocket(websocket, token)

    if user_id is None:
        return

    # Existing connection logic
    success = await manager.connect(websocket, client_id)

    if not success:
        return

    try:
        while True:
            message = await websocket.receive_json()
            await message_handler.handle(client_id, message)

    except WebSocketDisconnect:
        manager.disconnect(client_id)