import json
import os
import urllib.request

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"


def chat_ollama(message, model="llama3.2:3b", timeout=120):
    payload = json.dumps({"model": model, "messages": [{"role": "user", "content": message}], "stream": False}).encode("utf-8")
    req = urllib.request.Request(OLLAMA_URL, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["message"]["content"]


def chat_groq(message, api_key, model="openai/gpt-oss-120b", timeout=120):
    payload = json.dumps({"model": model, "messages": [{"role": "user", "content": message}]}).encode("utf-8")
    req = urllib.request.Request(GROQ_URL, data=payload, headers={"Content-Type": "application/json", "Authorization": "Bearer " + api_key}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"]


def think(message):
    try:
        return chat_ollama(message), "ollama-llama3.2:3b"
    except Exception as e:
        ollama_error = str(e)
    api_key = os.environ.get("GROQ_API_KEY", "")
    if api_key:
        try:
            return chat_groq(message, api_key), "groq-gpt-oss-120b"
        except Exception as e:
            return "Jarvis abhi soch nahi paya. Ollama: " + ollama_error + " Groq: " + str(e), "none"
    return "Jarvis abhi soch nahi paya. Ollama: " + ollama_error, "none"
