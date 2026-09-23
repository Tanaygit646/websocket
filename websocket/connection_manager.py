import typing
from fastapi import WebSocket
import datetime

class ConnectionManager:
    def __init__(self):
        self.active_connections: typing.Dict[str, WebSocket] = {}

    async def connect(self, websocket:WebSocket, client_id: str) -> bool:
        if client_id in self.active_connections:
            await websocket.accept()
            await websocket.send_text(f"{client_id} is already taken. Try again")
            await websocket.close()
            return False
        await websocket.accept()
        self.active_connections[client_id] = websocket
        return True

    def disconnect(self, client_id: str):
        self.active_connections.pop(client_id, None)

    async def broadcast_chat(self, message: str):
        for connection in self.active_connections.values():
            await connection.send_text(message)

    async def broadcast_connection(self, message: str):
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        full_message = f"[{timestamp}] {message}"
        for connection in self.active_connections.values():
            await connection.send_text(full_message)

    async def send_personal_message(self, message: str, client_id: str) -> bool:
        if client_id not in self.active_connections:
            return False
        websocket = self.active_connections[client_id]
        await websocket.send_text(message)
        return True
