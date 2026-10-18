from fastapi import WebSocket

class PrivateConnectionManager:
    def __init__(self):
        self.active_connsections : dict[int,WebSocket]={}

    async def connect(self,user_id:int,websocket:WebSocket):
        await websocket.accept()
        self.active_connsections[user_id]=websocket
    def disconnect(self,user_id:int , websocket:WebSocket):
        if self.active_connsections[user_id] is websocket:
            del self.active_connsections[user_id]

    async def send_personal_messages(self,user_id:int,message:dict)->bool:
        websocket=self.active_connsections.get(user_id)

        if websocket is None:
            return False
        try:
            await websocket.send_json(message)
            return True
        except Exception:
            self.disconnect(user_id,websocket)
            return False

private_connection_manager = PrivateConnectionManager()
