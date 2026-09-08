from fastapi import FastAPI,WebSocket,WebSocketDisconnect

app=FastAPI()

@app.websocket("/ws")
async def websocket_connection(websocket:WebSocket):
    await websocket.accept()
    try:
     while True:
         message = await websocket.receive_text()
         await websocket.send_text(message)
    except WebSocketDisconnect:
       print("client disconnected")

# @app.get("/")
# async def hello_code():
#     return{
#         "message":"home page"
#     }
@app.get("/")
async def hello_code():
    return{
        "message":"home page"
    }
@app.get("/welcome")
async def hello_code():
    return{
        "message":"welcome page"
    }
