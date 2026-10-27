import typing
import logging

from fastapi import WebSocket, WebSocketDisconnect

from .schemas import RandomMessage

logger = logging.getLogger(__name__)


class RandomMatchManager:
    def __init__(self):
        self.waiting_client: typing.Optional[
            typing.Tuple[int, str, WebSocket]
        ] = None
        self.partners: typing.Dict[int, int] = {}
        self.connections: typing.Dict[int, WebSocket] = {}
        self.usernames: typing.Dict[int, str] = {}

    async def connect_and_match(
        self,
        websocket: WebSocket,
        user_id: int,
        username: str,
    ):
        await websocket.accept()

        existing_connection = self.connections.get(user_id)
        if existing_connection is not None and existing_connection is not websocket:
            await self.disconnect(user_id, existing_connection)

        self.connections[user_id] = websocket
        self.usernames[user_id] = username

        if self.waiting_client is None:
            self.waiting_client = (user_id, username, websocket)

            await websocket.send_json({
                "type": "waiting",
                "message": "Waiting for a stranger...",
            })
            return

        partner_id, partner_username, partner_ws = self.waiting_client
        self.waiting_client = None
        if partner_id == user_id:
            self.waiting_client = (
                partner_id,
                partner_username,
                partner_ws,
            )
            await websocket.send_json({
                "type": "waiting",
                "message": "Waiting for a stranger...",
            })
            return

        self.partners[user_id] = partner_id
        self.partners[partner_id] = user_id
        await websocket.send_json({
            "type": "matched",
            "message": "Connected to a stranger!",
            "partner_user_id": partner_id,
            "partner_username": partner_username,
        })

        await partner_ws.send_json({
            "type": "matched",
            "message": "Connected to a stranger!",
            "partner_user_id": user_id,
            "partner_username": username,
        })

    async def relay(self, user_id: int, message: RandomMessage):
        partner_id = self.partners.get(user_id)

        if partner_id is not None and partner_id in self.connections:
            partner_ws = self.connections[partner_id]

            await partner_ws.send_json({
                "type": "message",
                "from": self.usernames.get(user_id, "Stranger"),
                "content": message.content,
            })
        else:
            websocket = self.connections.get(user_id)

            if websocket:
                await websocket.send_json({
                    "type": "error",
                    "message": "Stranger is disconnected.",
                })

    async def notify_user(
        self,
        user_id: int,
        notification: typing.Dict[str, typing.Any],
    ) -> bool:
        websocket = self.connections.get(user_id)
        if websocket is None:
            return False

        try:
            await websocket.send_json(notification)
        except (RuntimeError, WebSocketDisconnect):
            logger.warning(
                "Could not deliver random-chat notification to user %s",
                user_id,
                exc_info=True,
            )
            return False

        return True

    async def disconnect(self, user_id: int, websocket: WebSocket):
        if self.connections.get(user_id) is not websocket:
            return

        if (
            self.waiting_client is not None
            and self.waiting_client[0] == user_id
            and self.waiting_client[2] is websocket
        ):
            self.waiting_client = None

        partner_id = self.partners.pop(user_id, None)

        if partner_id is not None:
            if self.partners.get(partner_id) == user_id:
                self.partners.pop(partner_id, None)

            if partner_id in self.connections:
                await self.notify_user(partner_id, {
                    "type": "error",
                    "message": "Stranger disconnected.",
                })

        self.connections.pop(user_id, None)
        self.usernames.pop(user_id, None)


random_match = RandomMatchManager()