from .randomChatManager import RandomMatchManager
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from .schemas import RandomMessage
import json

router = APIRouter()

random_match = RandomMatchManager()

@router.websocket("/ws/random/{client_id}")
async def random_chat(websocket: WebSocket, client_id: str):
    await random_match.connect_and_match(websocket, client_id)
    try:
        while True:
            raw_data = await websocket.receive_text()
            try:
                data = json.loads(raw_data)

            except json.JSONDecodeError:
                data = {
                    "type": "message",
                    "content": raw_data
                }
            if isinstance(data, str):
                data = {
                    "type": "message",
                    "content": data
                }

            message = RandomMessage(**data)

            await random_match.relay(client_id, message)

    except WebSocketDisconnect:

        await random_match.disconnect(client_id)