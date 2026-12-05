import os
from datetime import datetime
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel
import brain
import memory
import settings

load_dotenv()
app = FastAPI(title="Jarvis")


class ChatIn(BaseModel):
    message: str


class DeleteIn(BaseModel):
    start: str
    end: str


@app.get("/")
def root():
    return {"service": "jarvis", "status": "building"}


@app.get("/chat")
def chat_page():
    base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    page = os.path.join(base, "frontend", "web-chat", "index.html")
    return FileResponse(page)


@app.get("/api/health")
def health():
    return {"ok": True, "service": "jarvis"}


@app.post("/api/chat")
def chat(body: ChatIn):
    reply, model = brain.think(body.message)
    memory.log_turn(body.message, reply, model)
    return {"reply": reply, "model": model}


@app.get("/api/memory")
def get_memory(day: str = ""):
    if not day:
        day = datetime.now().strftime("%Y-%m-%d")
    return {"day": day, "entries": memory.read_day(day)}


@app.delete("/api/memory")
def delete_memory(body: DeleteIn):
    deleted = memory.delete_range(body.start, body.end)
    return {"deleted": deleted, "start": body.start, "end": body.end}


@app.get("/api/settings")
def get_settings_api():
    return settings.get_settings()


@app.post("/api/settings")
def set_settings_api(body: dict):
    return settings.set_settings(body)
