import os
from datetime import datetime
from dotenv import load_dotenv
from fastapi import FastAPI, File, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
import access
import containers
import device
import brain
import commands
import learn
import phone_setup
import memory
import settings
import selfupdate
import selfcode
import timeutil

load_dotenv()
app = FastAPI(title="Jarvis")
SERVER_STARTED_AT = datetime.now().astimezone().isoformat()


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
    command_reply = commands.handle_command(body.message)
    if command_reply is not None:
        memory.log_turn(body.message, command_reply, "command")
        return {"reply": command_reply, "model": "command"}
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


@app.get("/api/phone-status")
def phone_status():
    return {"devices": phone_setup.list_devices(), "adb": os.path.exists(phone_setup.ADB)}


@app.post("/api/setup-phone")
def setup_phone_api():
    base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    apk = os.path.join(base, "frontend", "phone-app", "jarvis.apk")
    return phone_setup.setup_phone(apk)


@app.post("/api/upload")
async def upload(file: UploadFile = File(...)):
    base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    folder = os.path.join(base, "data", "uploads")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, file.filename)
    content = await file.read()
    with open(path, "wb") as f:
        f.write(content)
    return {"filename": file.filename, "size": len(content), "path": path}


class AppIn(BaseModel):
    app: str


@app.get("/api/access")
def get_access_api():
    return access.get_access()


@app.post("/api/access/block")
def block_app_api(body: AppIn):
    return {"blocked_apps": access.block_app(body.app)}


@app.post("/api/access/unblock")
def unblock_app_api(body: AppIn):
    return {"blocked_apps": access.unblock_app(body.app)}


@app.get("/api/containers")
def get_containers_api():
    return containers.get_containers()


class DeviceRunIn(BaseModel):
    target: str
    command: str


class VSCodeIn(BaseModel):
    path: str


@app.post("/api/device/run")
def device_run(body: DeviceRunIn):
    if body.target == "kali":
        return device.run_kali(body.command)
    return device.run_windows(body.command)


@app.get("/api/device/kali-status")
def device_kali_status():
    return device.kali_status()


@app.post("/api/device/vscode")
def device_vscode(body: VSCodeIn):
    return device.open_vscode(body.path)


@app.get("/api/device/chrome-tabs")
def device_chrome_tabs():
    return device.chrome_tabs()


@app.get("/api/version")
def version_api():
    return {
        "service": "jarvis",
        "head": selfupdate.git_head(),
        "started_at": SERVER_STARTED_AT,
        "self_update": selfupdate.read_marker(),
    }


@app.get("/api/self-heal")
def self_heal_api():
    return selfupdate.self_heal()


@app.post("/api/self-update")
def self_update_api():
    return selfupdate.self_update()


class LearnIn(BaseModel):
    topic: str


@app.post("/api/learn")
def learn_api(body: LearnIn):
    return learn.learn_skill(body.topic)


@app.get("/api/skills")
def skills_api():
    return {"skills": learn.list_skills()}


@app.post("/api/learn/queue")
def learn_queue_api(body: LearnIn):
    return learn.queue_learn(body.topic)


class SelfCodeIn(BaseModel):
    description: str


@app.post("/api/self-code")
def self_code_api(body: SelfCodeIn):
    return selfcode.queue_feature(body.description)


@app.get("/api/self-code/status")
def self_code_status_api():
    return selfcode.get_status()


@app.post("/api/self-code/run-queued")
def self_code_run_api():
    return selfcode.run_queued()

@app.get("/api/time")
def get_time():
    return timeutil.now_ist()
