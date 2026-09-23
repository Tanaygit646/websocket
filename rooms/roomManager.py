import fastapi
import typing
import datetime
class room_manager:
    def __init__(self):
        self.rooms: typing.Dict[str, typing.Dict[str, fastapi.WebSocket]] = {}

    async def join_room(self, room: str, client_id: str, websocket: fastapi.WebSocket) -> bool:
        if room not in self.rooms:
            self.rooms[room] = {}

        existing = self.rooms[room].get(client_id)
        if existing is not None and existing is not websocket:
            try:
                await existing.close()
            except Exception:
                pass

        self.rooms[room][client_id] = websocket
        return True

    def leave_room(self, room: str, client_id: str):
        if room in self.rooms:
            self.rooms[room].pop(client_id, None)
            if not self.rooms[room]:
                del self.rooms[room]

    async def broadcast_room(self, room: str, message: str):
        if room not in self.rooms:
            return
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        full_message = f"[{timestamp}] {message}"
        for client_id, connection in list(self.rooms[room].items()):
            try:
                await connection.send_text(full_message)
            except Exception:
                self.leave_room(room, client_id)
