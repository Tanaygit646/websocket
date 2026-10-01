from pydantic import BaseModel

class RoomMessage(BaseModel):
    type:str
    message:str
