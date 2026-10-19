from fastapi import WebSocket


class PrivateConnectionManager:
    def __init__(self):
        self.active_connections: dict[int, WebSocket] = {}

    async def connect(self, user_id: int, websocket: WebSocket):
        await websocket.accept()
        self.active_connections[user_id] = websocket

    def disconnect(self, user_id: int, websocket: WebSocket):
        if self.active_connections.get(user_id) is websocket:
            del self.active_connections[user_id]
    async def send_personal_message(
        self,
        user_id: int,
        message: dict
    ) -> bool:
        websocket = self.active_connections.get(user_id)

        if websocket is None:
            return False

        try:
            await websocket.send_json(message)
            return True
        except Exception as error:
            print(f"WebSocket delivery failed for user {user_id}: {error}")
            self.disconnect(user_id, websocket)
            return False


private_connection_manager = PrivateConnectionManager()