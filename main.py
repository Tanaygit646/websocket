import fastapi
import typing
import datetime

class ConnectionManager:
    def __init__(self):
        self.active_connections: typing.Dict[str, fastapi.WebSocket] = {}
                
    async def connect(self, websocket: fastapi.WebSocket, client_id: str):
        await websocket.accept()
        self.active_connections[client_id] = websocket

    def disconnect(self, client_id: str):
        self.active_connections.pop(client_id, None)

    async def broadcast(self, message: str):
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        full_message = f"[{timestamp}] {message}"
        for connection in self.active_connections.values():
            await connection.send_text(full_message)


app = fastapi.FastAPI()
manager = ConnectionManager()

@app.websocket("/ws/{client_id}")
async def websocket_connection(websocket: fastapi.WebSocket, client_id: str):
    await manager.connect(websocket, client_id)
    await manager.broadcast(f"🟢 {client_id} has connected")
    try:
        while True:
            message = await websocket.receive_text()
            await manager.broadcast(f"{client_id}: {message}")
    except fastapi.WebSocketDisconnect:
        manager.disconnect(client_id)
        await manager.broadcast(f"🔴 {client_id} has disconnected")