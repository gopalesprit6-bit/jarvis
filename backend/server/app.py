import os
from fastapi import FastAPI

app = FastAPI(title="Jarvis")


@app.get("/")
def root():
    return {"service": "jarvis", "status": "building"}


@app.get("/api/health")
def health():
    return {"ok": True, "service": "jarvis"}
