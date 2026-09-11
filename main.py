from fastapi import FastAPI,WebSocket

app=FastAPI();

@app.websocket("/ws")
async def websocket_connection(websocket:WebSocket):
    await websocket.accept()

    while True:
        message = await websocket.receive_text()
        await websocket.send_text(f"You said:-{message}")

@app.get("/")
async def welcome():
    return {
        "message":"Hello"
    }