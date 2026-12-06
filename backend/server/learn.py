import json
import os
import re
from datetime import datetime

import brain


def _base_dir():
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _data_dir():
    folder = os.path.join(_base_dir(), "data")
    os.makedirs(folder, exist_ok=True)
    return folder


def _skills_dir():
    folder = os.path.join(_data_dir(), "skills")
    os.makedirs(folder, exist_ok=True)
    return folder


def _slug(topic):
    slug = re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-")
    return slug[:80] or "skill"


def _load_json(path, default):
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            return json.load(f)
    except Exception:
        return default


def _save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def learn_skill(topic):
    topic = (topic or "").strip()
    if not topic:
        return {"ok": False, "error": "Empty topic."}
    prompt = (
        "Teach me this topic in simple, practical steps: " + topic
        + ". Give a short explanation, then 3 to 5 practical commands or examples, "
        + "then one common mistake to avoid. Keep it clear and beginner-friendly."
    )
    reply, model = brain.think(prompt)
    if not reply or "soch nahi paya" in reply:
        return {"ok": False, "error": "Brain could not answer this topic right now."}
    slug = _slug(topic)
    filename = slug + ".md"
    path = os.path.join(_skills_dir(), filename)
    now = datetime.now().astimezone().isoformat()
    content = "# " + topic + "\n\nLearned: " + now + " (model: " + model + ")\n\n" + reply + "\n"
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    index_path = os.path.join(_data_dir(), "learning.json")
    entries = _load_json(index_path, [])
    if not isinstance(entries, list):
        entries = []
    entries = [e for e in entries if isinstance(e, dict) and e.get("topic") != topic]
    entry = {"topic": topic, "file": filename, "learned_at": now, "status": "learned", "model": model}
    entries.append(entry)
    _save_json(index_path, entries)
    first_line = ""
    for line in reply.splitlines():
        if line.strip():
            first_line = line.strip()
            break
    return {"ok": True, "topic": topic, "file": filename, "path": path, "summary": first_line, "model": model}


def list_skills():
    entries = _load_json(os.path.join(_data_dir(), "learning.json"), [])
    if not isinstance(entries, list):
        return []
    return entries


def queue_learn(topic):
    topic = (topic or "").strip()
    if not topic:
        return {"ok": False, "error": "Empty topic."}
    path = os.path.join(_data_dir(), "learn-queue.json")
    queue = _load_json(path, [])
    if not isinstance(queue, list):
        queue = []
    queue.append({"topic": topic, "queued_at": datetime.now().astimezone().isoformat()})
    _save_json(path, queue)
    return {"ok": True, "topic": topic, "queue_length": len(queue)}
