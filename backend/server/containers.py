import json
import os
import re
from datetime import datetime


def _base_dir():
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _containers_folder():
    folder = os.path.join(_base_dir(), "data", "containers")
    os.makedirs(folder, exist_ok=True)
    return folder


def _error_log_path():
    return os.path.join(_base_dir(), "data", "containers-error.log")


def _log_error(where, error):
    try:
        with open(_error_log_path(), "a", encoding="utf-8") as f:
            f.write(datetime.now().isoformat() + " [" + where + "] " + str(error) + "\n")
    except Exception:
        pass


DEFAULT_NAMES = ["Mili Chandni", "Baldev Mandal", "Shreya Bam"]


def _names_path():
    return os.path.join(_containers_folder(), "people-names.json")


def _load_names():
    path = _names_path()
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                names = json.load(f)
            if isinstance(names, list) and names:
                return names
        except Exception as e:
            _log_error("load_names", e)
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_NAMES, f, indent=2, ensure_ascii=False)
    except Exception as e:
        _log_error("seed_names", e)
    return list(DEFAULT_NAMES)


SECRET_PATTERN = re.compile(r"\b(password|api\s*key|secret|otp|token|pin)\b", re.IGNORECASE)

TASK_PATTERNS = [
    r"\b\d{4}-\d{2}-\d{2}\b",
    r"\b\d{1,2}/\d{1,2}(/\d{2,4})?\b",
    r"\b\d{1,2}:\d{2}\b",
    r"\b\d{1,2}\s*baje\b",
    r"\b(kal|tomorrow|aaj|today|parso|monday|tuesday|wednesday|thursday|friday|saturday|sunday|somwar|mangalwar|budhwar|guruwar|shukrawar|shaniwar|raviwar)\b",
]


def _load_json_list(path):
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except Exception as e:
        _log_error("load_" + os.path.basename(path), e)
        return []


def _save_json_list(path, data):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        _log_error("save_" + os.path.basename(path), e)


def _find_date_hint(text):
    for pattern in TASK_PATTERNS:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            return m.group(0)
    return ""


def _get_vault_key():
    from cryptography.fernet import Fernet
    folder = os.path.join(_base_dir(), "data")
    os.makedirs(folder, exist_ok=True)
    key_path = os.path.join(folder, "vault.key")
    if os.path.exists(key_path):
        with open(key_path, "rb") as f:
            return f.read().strip()
    key = Fernet.generate_key()
    with open(key_path, "wb") as f:
        f.write(key)
    return key


def _vault_append(entry):
    try:
        from cryptography.fernet import Fernet
        key = _get_vault_key()
        fernet = Fernet(key)
        path = os.path.join(_containers_folder(), "vault.json.enc")
        token = fernet.encrypt(json.dumps(entry, ensure_ascii=False).encode("utf-8")).decode("utf-8")
        with open(path, "a", encoding="utf-8") as f:
            f.write(token + "\n")
    except Exception as e:
        _log_error("vault_append", e)


def _vault_count():
    path = os.path.join(_containers_folder(), "vault.json.enc")
    if not os.path.exists(path):
        return 0
    try:
        with open(path, "r", encoding="utf-8") as f:
            return len([line for line in f if line.strip()])
    except Exception as e:
        _log_error("vault_count", e)
        return 0


def _remember_name_from_text(text):
    m = re.search(r"remember that\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)", text)
    if m:
        return m.group(1)
    return None


def sort_turn(user_message, jarvis_reply):
    try:
        text = (user_message or "") + " " + (jarvis_reply or "")
        now = datetime.now().isoformat()
        folder = _containers_folder()
        try:
            names = _load_names()
            found = None
            for name in names:
                if name.lower() in text.lower():
                    found = name
                    break
            new_name = _remember_name_from_text(user_message or "")
            if new_name and new_name not in names:
                names.append(new_name)
                try:
                    with open(_names_path(), "w", encoding="utf-8") as f:
                        json.dump(names, f, indent=2, ensure_ascii=False)
                except Exception as e:
                    _log_error("save_names", e)
                found = new_name
            if found:
                people = _load_json_list(os.path.join(folder, "people.json"))
                people.append({"time_logged": now, "person": found, "text": user_message})
                _save_json_list(os.path.join(folder, "people.json"), people)
        except Exception as e:
            _log_error("people", e)
        try:
            hint = _find_date_hint(text)
            if hint:
                tasks = _load_json_list(os.path.join(folder, "tasks.json"))
                tasks.append({"time_logged": now, "text": user_message, "date_hint": hint})
                _save_json_list(os.path.join(folder, "tasks.json"), tasks)
        except Exception as e:
            _log_error("tasks", e)
        try:
            if SECRET_PATTERN.search(text):
                _vault_append({"time_logged": now, "text": user_message})
        except Exception as e:
            _log_error("vault", e)
    except Exception as e:
        _log_error("sort_turn", e)


def get_containers():
    folder = _containers_folder()
    return {
        "people": _load_json_list(os.path.join(folder, "people.json")),
        "tasks": _load_json_list(os.path.join(folder, "tasks.json")),
        "vault_count": _vault_count(),
    }
