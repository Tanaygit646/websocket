from .randomChatManager import RandomMatchManager
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter()


random_match = RandomMatchManager()


@router.websocket("/ws/random/{client_id}")
async def random_chat(websocket: WebSocket, client_id: str):
    await random_match.connect_and_match(websocket, client_id)
    try:
        while True:
            message = await websocket.receive_text()
            await random_match.relay(client_id, message)
    except WebSocketDisconnect:
        await random_match.disconnect(client_id)
