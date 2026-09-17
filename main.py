import fastapi
import typing
import datetime

class ConnectionManager:
    def __init__(self):
        self.active_connections: typing.Dict[str, fastapi.WebSocket] = {}
                
    async def connect(self, websocket: fastapi.WebSocket, client_id: str)->bool:
        if client_id in self.active_connections:
            await websocket.accept()
            await websocket.send_text(f"{client_id} is already taken.Try again")
            await websocket.close()
            return False
        await websocket.accept()
        self.active_connections[client_id] = websocket
        return True

    def disconnect(self, client_id: str):
        self.active_connections.pop(client_id, None)

    async def broadcast_chat(self,messgae:str):
        full_message = messgae;
        for connection in self.active_connections.values():
            await connection.send_text(full_message)

    async def broadcast_connection(self, message: str):
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        full_message = f"[{timestamp}] {message}"
        for connection in self.active_connections.values():
            await connection.send_text(full_message) 

    async def send_personal_message(self,message:str,client_id:str)->bool:
        if client_id not in self.active_connections:
            return False
        websocket = self.active_connections[client_id]
        await websocket.send_text(message)
        return True

class MessageHandler:
    def __init__(self,manager:ConnectionManager):
        self.manager = manager

    async def handle(self, sender_id: str, message: str):
        if message.startswith("/whisper "):
            await self._handle_whisper(sender_id, message)
        else:
            await self.manager.broadcast_chat(f"{sender_id}: {message}")

    
    async def _handle_whisper(self,sender_id:str,message:str):
        parts = message.split(" ",2)
        if len(parts)>3:
            await self.manager.send_personal_message("⚠️ Usage: /whisper <username> <message>", sender_id)
            return
        target_id=parts[1]
        whisper_text = parts[2]
        sent = await self.manager.send_personal_message(
            f"🤫 (whisper from {sender_id}): {whisper_text}", target_id
        )

        if sent:
            await self.manager.send_personal_message(
                f"🤫 (whisper to {target_id}): {whisper_text}", sender_id
            )
        else:
            await self.manager.send_personal_message(
                f"⚠️ User '{target_id}' not found or offline.", sender_id
            )



app = fastapi.FastAPI()
manager = ConnectionManager()
message_handler = MessageHandler(manager)

@app.websocket("/ws/{client_id}")
async def websocket_connection(websocket: fastapi.WebSocket, client_id: str):
    success = await manager.connect(websocket,client_id)
    if not success:
        return
    await manager.broadcast_connection(f"🟢 {client_id} has connected")
    try:
        while True:
            message = await websocket.receive_text()
            await message_handler.handle(client_id,message)
    except fastapi.WebSocketDisconnect:
        manager.disconnect(client_id)
        await manager.broadcast_connection(f"🔴 {client_id} has disconnected")
    finally:
        await manager.broadcast_chat(f"{client_id} is now gone")