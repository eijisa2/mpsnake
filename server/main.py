from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from .config import settings
from .game.manager import GameManager

app = FastAPI(title="Pitonlarin Savasi")
manager = GameManager()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_headers=["*"],
    allow_methods=["*"],
)

app.mount(
    "/client/static",
    StaticFiles(directory="client/static"),
    name="static",
)


@app.on_event("startup")
async def startup() -> None:
    await manager.start()


@app.get("/")
async def get_index() -> HTMLResponse:
    with open("client/static/index.html", "r", encoding="utf-8") as html_file:
        return HTMLResponse(html_file.read())


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    player_name = websocket.query_params.get("name")
    player_id = await manager.register(websocket, player_name)
    try:
        while True:
            message = await websocket.receive_json()
            if message.get("type") == "direction":
                await manager.handle_direction(player_id, message["payload"])
            elif message.get("type") == "respawn":
                await manager.handle_respawn(player_id)
    except WebSocketDisconnect:
        await manager.unregister(player_id)
