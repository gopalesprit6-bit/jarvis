import json
import os
from datetime import datetime


def base_dir():
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def log_folder():
    folder = os.path.join(base_dir(), "data", "memory-log")
    os.makedirs(folder, exist_ok=True)
    return folder


def log_turn(user_message, jarvis_reply, model):
    day = datetime.now().strftime("%Y-%m-%d")
    path = os.path.join(log_folder(), day + ".jsonl")
    entry = {"time": datetime.now().isoformat(), "user": user_message, "jarvis": jarvis_reply, "model": model}
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    try:
        import containers
        containers.sort_turn(user_message, jarvis_reply)
    except Exception:
        pass
    return path


def read_day(day):
    path = os.path.join(log_folder(), day + ".jsonl")
    if not os.path.exists(path):
        return []
    entries = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                entries.append(json.loads(line))
    return entries


def _parse_time(value):
    t = datetime.fromisoformat(value)
    if t.tzinfo is not None:
        t = t.replace(tzinfo=None)
    return t


def delete_range(start_iso, end_iso):
    start = _parse_time(start_iso)
    end = _parse_time(end_iso)
    deleted = 0
    folder = log_folder()
    for name in os.listdir(folder):
        if not name.endswith(".jsonl"):
            continue
        path = os.path.join(folder, name)
        kept = []
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                entry = json.loads(line)
                try:
                    t = _parse_time(entry["time"])
                except Exception:
                    kept.append(line)
                    continue
                if start <= t < end:
                    deleted += 1
                else:
                    kept.append(line)
        with open(path, "w", encoding="utf-8") as f:
            for line in kept:
                f.write(line + "\n")
    return deleted
