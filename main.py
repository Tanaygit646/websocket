from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from typing import List,Dict

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str,WebSocket] = {}

    async def connect(self, websocket: WebSocket,client_id:str):
        await websocket.accept()
        self.active_connections[client_id] = websocket

    def disconnect(self, websocket: WebSocket,client_id:str):
        self.active_connections.pop(client_id,websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        for connection in self.active_connections.values():
            await connection.send_text(message)


app = FastAPI()
manager = ConnectionManager()

@app.websocket("/ws/{client_id}")
async def websocket_connection(websocket: WebSocket,client_id:str):
    await manager.connect(websocket,client_id)
    await manager.send_personal_message("Welcome! you are connected.",websocket)
    await manager.broadcast(f"🟢 {client_id} has joined")
    try:
        while True:
            message = await websocket.receive_text()
            await manager.broadcast(f"You said:- {message}")
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        await manager.broadcast(f"🔴 {client_id} has disconnected")
    finally:
        print("cleanup complete")

@app.get("/")
async def welcome():
    return {"message": "Hello"}