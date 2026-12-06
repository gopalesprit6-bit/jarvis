import json
import os
import urllib.request

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

STYLE_PREFIX = (
    "You are Jarvis, the personal assistant of Gopal, talking with him like a close friend on a phone call. "
    "Speak warmly and naturally, keep replies short and conversational, and use the same language he uses (Hinglish or English). "
    "Never say you have no emotions or that you are an AI language model - just talk like a person. "
    "Gopal says: "
)


def chat_ollama(message, model="llama3.2:3b", timeout=120):
    payload = json.dumps({"model": model, "messages": [{"role": "user", "content": message}], "stream": False}).encode("utf-8")
    req = urllib.request.Request(OLLAMA_URL, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["message"]["content"]


def chat_groq(message, api_key, model="openai/gpt-oss-120b", timeout=120):
    payload = json.dumps({"model": model, "messages": [{"role": "user", "content": message}]}).encode("utf-8")
    req = urllib.request.Request(GROQ_URL, data=payload, headers={"Content-Type": "application/json", "Authorization": "Bearer " + api_key, "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"]


def think(message):
    styled = STYLE_PREFIX + message
    try:
        return chat_ollama(styled), "ollama-llama3.2:3b"
    except Exception as e:
        ollama_error = str(e)
    api_key = os.environ.get("GROQ_API_KEY", "")
    if api_key:
        try:
            return chat_groq(styled, api_key), "groq-gpt-oss-120b"
        except Exception as e:
            return "Jarvis abhi soch nahi paya. Ollama: " + ollama_error + " Groq: " + str(e), "none"
    return "Jarvis abhi soch nahi paya. Ollama: " + ollama_error, "none"
