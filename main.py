from fastapi import FastAPI
from websocket.connection_manager import ConnectionManager
from websocket.message_handler import MessageHandler
from rooms.router import router as room_router 
from chat.router import router as chat_router
from random_chat.router import router as random_chat_router

app = FastAPI()

app.include_router(room_router)
app.include_router(chat_router)
app.include_router(random_chat_router)

@app.get("/")
async def welcome():
    return {"message": "WebSocket server running. See /ws/{client_id}, /ws/room/{room_id}/{client_id}, /ws/random/{client_id}"}