import fastapi
import typing
import datetime
from .schemas import RandomMessage

class RandomMatchManager:
    def __init__(self):
        self.waiting_client: typing.Optional[typing.Tuple[str, fastapi.WebSocket]] = None
        self.partners: typing.Dict[str, str] = {}
        self.connections: typing.Dict[str, fastapi.WebSocket] = {}

    async def connect_and_match(self, websocket: fastapi.WebSocket, client_id: str):
        await websocket.accept()
        self.connections[client_id] = websocket

        if self.waiting_client is None:
            self.waiting_client = (client_id, websocket)
            await websocket.send_json({
                "type":"text",
                "message":"Waiting for stranger"
            })
        else:
            partner_id, partner_ws = self.waiting_client
            self.waiting_client = None

            self.partners[client_id] = partner_id
            self.partners[partner_id] = client_id

            await websocket.send_json({
                "type":"matched",
                "message":"Connnected to a stranger"
            })
            await partner_ws.send_json({
                "type":"matched",
                "message":"Connnected to a stranger"
            })

    async def relay(self, client_id: str, message: RandomMessage):
        partner_id = self.partners.get(client_id)
        if partner_id and partner_id in self.connections:
            await self.connections[partner_id].send_json({
                "type":"message",
                "from":"stranger",
                "content":message.content
            })
        else:
            if client_id in self.connections:
                await self.connections[client_id].send_json({
                    "type":"error",
                    "message":"Stranher is now disconnect"
                })

    async def disconnect(self, client_id: str):
        if self.waiting_client and self.waiting_client[0] == client_id:
            self.waiting_client = None

        partner_id = self.partners.pop(client_id, None)
        if partner_id:
            self.partners.pop(partner_id, None)
            if partner_id in self.connections:
                await self.connections[partner_id].send_json({
                    "type":"error",
                    "message":"Stranger disconected"
                })

        self.connections.pop(client_id, None)
