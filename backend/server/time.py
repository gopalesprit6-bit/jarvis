from datetime import datetime
from pydantic import BaseModel
import pytz

class Time(BaseModel):
    time: str
    date: str
    timezone: str

@app.get("/api/time")
def time():
    now = datetime.now(pytz.timezone("Asia/Kolkata"))
    return Time(time=now.strftime("%H:%M:%S"), date=now.strftime("%Y-%m-%d"), timezone="Asia/Kolkata")

@app.get("/api/time")
def chat_page():
    message = input("What time is it?")
    return Time(time=message, date=datetime.now().strftime("%Y-%m-%d"), timezone="Asia/Kolkata")