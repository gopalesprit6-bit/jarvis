"""Jarvis self-coding: write new feature code for itself, test it, deploy it.

How it works: queue a feature description, Jarvis asks its own brain
(Groq first for code, Ollama fallback: the local 3B model fails the JSON contract too often) for the code as JSON, writes new files or
small anchor edits (or deletes a bad file), compile checks and import
checks every changed file, runs the Phase 6 test harness when voice mode
allows it, and only then commits and pushes to main. Any failure discards
every change the job made, so the working tree stays clean.

Endpoints: POST /api/self-code queues a feature, GET /api/self-code/status
shows jobs, POST /api/self-code/run-queued starts the next queued job.
Chat: say add feature <description> and Jarvis queues it.

Free-time hook: when the server is idle, call run_queued() (or POST
/api/self-code/run-queued) to build the next queued feature. No scheduler
is built in v1 on purpose, keep the loop explicit.

Safety rules, hard coded in v1: never touch data/ (memory log, vault,
voiceprint, settings), never touch .env, never edit selfcode.py or
selfupdate.py, compile check before commit, push only after tests pass.
A job refuses only when the plan would overwrite a file that already has
uncommitted changes; other dirty files are logged and left alone.
The import check verifies the loaded module file really is the changed
file, so a new module that shadows a stdlib name can never pass.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import urllib.request
from datetime import datetime
from dotenv import load_dotenv

import brain
import selfupdate

load_dotenv()

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(BASE, "data")
SERVER_DIR = os.path.join(BASE, "backend", "server")
QUEUE_PATH = os.path.join(DATA, "selfcode-queue.json")
LOG_PATH = os.path.join(DATA, "selfcode.log")
RUNNING_PATH = os.path.join(DATA, "selfcode-running")
VENV_PYTHON = os.path.join(BASE, ".venv", "Scripts", "python.exe")
GIT = selfupdate.git_exe()

LOCK = threading.Lock()
MAX_ATTEMPTS = 2

FORBIDDEN = (
    "data/",
    ".env",
    "backend/server/selfcode.py",
    "backend/server/selfupdate.py",
)


def _log(line):
    stamp = datetime.now().astimezone().isoformat(timespec="seconds")
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(stamp + " " + line + "\n")
    except Exception:
        pass


def _read_text(path):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return f.read()
    except Exception:
        return ""


def _load_queue():
    if not os.path.exists(QUEUE_PATH):
        return []
    try:
        with open(QUEUE_PATH, encoding="utf-8-sig") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _save_queue(items):
    with open(QUEUE_PATH, "w", encoding="utf-8") as f:
        json.dump(items, f, indent=2, ensure_ascii=False)


def _update_job(queued_at, status, result, commit):
    items = _load_queue()
    for item in items:
        if item.get("queued_at") == queued_at:
            item["status"] = status
            item["result"] = result
            item["commit"] = commit
            break
    _save_queue(items)


def _slug(text):
    s = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return s[:60] or "feature"


def queue_feature(description):
    description = (description or "").strip()
    if not description:
        return {"queued": False, "error": "empty description"}
    items = _load_queue()
    items.append({"description": description, "queued_at": datetime.now().astimezone().isoformat(), "status": "queued", "result": "", "commit": ""})
    _save_queue(items)
    _log("QUEUED " + description)
    t = threading.Thread(target=_drain_queue, daemon=True)
    t.start()
    return {"queued": True, "position": len(items)}


def get_status():
    items = _load_queue()
    return {"running": os.path.exists(RUNNING_PATH), "jobs": items[-10:]}


def run_queued():
    items = _load_queue()
    pending = [i for i in items if i.get("status") == "queued"]
    if not pending:
        return {"started": False, "reason": "queue empty"}
    if os.path.exists(RUNNING_PATH):
        return {"started": False, "reason": "a job is already running"}
    t = threading.Thread(target=_drain_queue, daemon=True)
    t.start()
    return {"started": True, "description": pending[0].get("description", "")}


def _drain_queue():
    if not LOCK.acquire(blocking=False):
        return
    try:
        while True:
            items = _load_queue()
            job = None
            for item in items:
                if item.get("status") == "queued":
                    job = item
                    break
            if job is None:
                return
            queued_at = job.get("queued_at", "")
            _update_job(queued_at, "running", "", "")
            result = add_feature(job.get("description", ""))
            if result.get("ok"):
                _update_job(queued_at, "done", "committed", str(result.get("commit", "")))
            else:
                _update_job(queued_at, "failed", str(result.get("error", "unknown error")), "")
    finally:
        LOCK.release()


def _ask_brain(prompt):
    key = os.environ.get("GROQ_API_KEY", "")
    if key:
        try:
            return brain.chat_groq(prompt, key, timeout=240), "groq-gpt-oss-120b"
        except Exception as e:
            _log("BRAIN-GROQ-FAILED " + str(e)[:200])
    try:
        return brain.chat_ollama(prompt, timeout=240), "ollama-llama3.2:3b"
    except Exception as e:
        _log("BRAIN-OLLAMA-FAILED " + str(e)[:200])
    raise RuntimeError("both brain backends failed for code generation")


def _build_prompt(description, extra):
    app_code = _read_text(os.path.join(SERVER_DIR, "app.py"))
    cmd_code = _read_text(os.path.join(SERVER_DIR, "commands.py"))
    prompt = (
        "You are a Python developer adding a small feature to Jarvis, a FastAPI server. "
        "Reply with ONLY one JSON object, no markdown fences, no explanation. "
        "Feature: " + description + "\n"
        "Rules: new code goes in backend/server/ as .py files. Small features only. "
        "Never touch data/, .env, backend/server/selfcode.py, backend/server/selfupdate.py. "
        "No new pip dependencies. Python 3.12, double quotes for strings. "
        "A new module alone does nothing: wire it into app.py with an edit (import + route) and into commands.py with an edit (chat branch), or the feature does not exist. "
        "Never name a module the same as a Python stdlib module (time, json, os, sys, datetime, random). "
        "Use zoneinfo from the stdlib for timezones, never pytz (not installed). "
        "New modules must be importable standalone: no undefined names, no input() calls, no top-level code that blocks. "
        "JSON shape: {\"files\": [{\"path\": \"backend/server/<name>.py\", \"content\": \"<full file>\"}], "
        "\"edits\": [{\"path\": \"backend/server/app.py\", \"anchor\": \"<exact text from the file, must occur exactly once>\", \"replacement\": \"<new text>\"}], "
        "\"delete\": [\"backend/server/<old>.py\"], "
        "\"note\": \"<one line>\"}. "
        "Use files for brand new files, edits for changes to existing files, delete only to remove a bad file this feature replaces. "
        "Keep it minimal: one new module at most, plus the smallest edits needed to wire it in. "
        + (("\nPrevious attempt failed: " + extra + "\nFix the problem and try again.") if extra else "") +
        "\nCurrent backend/server/app.py:\n" + app_code +
        "\nCurrent backend/server/commands.py:\n" + cmd_code
    )
    return prompt


def _parse_reply(text):
    raw = (text or "").strip()
    if raw.startswith("`"):
        lines = [l for l in raw.splitlines() if not l.strip().startswith("`")]
        raw = "\n".join(lines).strip()
    start = raw.find("{")
    if start < 0:
        raise ValueError("no JSON object in model reply")
    body = raw[start:]
    try:
        obj, _ = json.JSONDecoder().raw_decode(body)
        return obj
    except Exception:
        pass
    fixed = re.sub(r",\s*([}\]])", r"\1", body)
    try:
        obj, _ = json.JSONDecoder().raw_decode(fixed)
        return obj
    except Exception as e:
        raise ValueError("could not parse model JSON: " + str(e)[:200])


def _check_path(rel):
    p = (rel or "").replace("\\", "/").strip()
    if not p or p.startswith("/") or ".." in p.split("/"):
        raise ValueError("bad path: " + p)
    if not p.endswith(".py"):
        raise ValueError("only .py files in v1: " + p)
    if p.startswith("data/") or p == ".env":
        raise ValueError("forbidden path: " + p)
    if p in FORBIDDEN:
        raise ValueError("forbidden path: " + p)
    if not (p.startswith("backend/") or p.startswith("scripts/") or p.startswith("tests/")):
        raise ValueError("path must be under backend/, scripts/ or tests/: " + p)
    return p


def _check_conflicts(plan):
    wanted = set()
    for item in (plan.get("files", []) or []) + (plan.get("edits", []) or []):
        try:
            wanted.add(_check_path(item.get("path", "")))
        except Exception:
            pass
    for rel in plan.get("delete", []) or []:
        try:
            wanted.add(_check_path(rel))
        except Exception:
            pass
    r = selfupdate._run([GIT, "status", "--porcelain"], cwd=BASE, timeout=30)
    dirty = []
    for line in (r["out"] or "").splitlines():
        if line and not line.startswith("??"):
            dirty.append(line[3:].strip().replace("\\", "/"))
    clash = sorted(set(dirty) & wanted)
    if clash:
        raise ValueError("working tree has uncommitted changes to " + ", ".join(clash) + " - refusing to overwrite")
    if dirty:
        _log("DIRTY-NONCONFLICT " + ", ".join(dirty))


def _apply(plan, state):
    changed = state["changed"]
    created = state["created"]
    originals = state["originals"]
    files = plan.get("files", []) or []
    edits = plan.get("edits", []) or []
    deletes = plan.get("delete", []) or []
    written = set()
    for item in files:
        written.add((item.get("path", "") or "").replace(chr(92), "/").strip())
    for item in edits:
        written.add((item.get("path", "") or "").replace(chr(92), "/").strip())
    clash = written & set((d or "").replace(chr(92), "/").strip() for d in deletes)
    if clash:
        raise ValueError("path in both write and delete: " + ", ".join(sorted(clash)))
    for item in files:
        path = _check_path(item.get("path", ""))
        content = item.get("content", "")
        if not isinstance(content, str) or not content.strip():
            raise ValueError("empty content for " + path)
        full = os.path.join(BASE, *path.split("/"))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        if os.path.exists(full):
            originals[full] = _read_text(full)
        else:
            created.append(full)
        with open(full, "w", encoding="utf-8") as f:
            f.write(content)
        changed.append(full)
    for item in edits:
        path = _check_path(item.get("path", ""))
        anchor = item.get("anchor", "")
        replacement = item.get("replacement", "")
        full = os.path.join(BASE, *path.split("/"))
        if not os.path.exists(full):
            raise ValueError("edit target missing: " + path)
        current = _read_text(full)
        if current.count(anchor) != 1:
            raise ValueError("anchor must occur exactly once in " + path + " (found " + str(current.count(anchor)) + ")")
        if full not in originals:
            originals[full] = current
        with open(full, "w", encoding="utf-8") as f:
            f.write(current.replace(anchor, replacement, 1))
        changed.append(full)
    for rel in deletes:
        path = _check_path(rel)
        full = os.path.join(BASE, *path.split("/"))
        if not os.path.exists(full):
            raise ValueError("delete target missing: " + path)
        if full not in originals:
            originals[full] = _read_text(full)
        os.remove(full)
        changed.append(full)
    return state


def _rollback(state):
    for full, content in state.get("originals", {}).items():
        try:
            with open(full, "w", encoding="utf-8") as f:
                f.write(content)
        except Exception as e:
            _log("ROLLBACK-FAILED " + full + " " + str(e)[:150])
    for full in state.get("created", []):
        try:
            if os.path.exists(full):
                os.remove(full)
        except Exception as e:
            _log("ROLLBACK-REMOVE-FAILED " + full + " " + str(e)[:150])


def _compile_check(changed):
    py = VENV_PYTHON if os.path.exists(VENV_PYTHON) else sys.executable
    for full in changed:
        if not os.path.exists(full):
            continue
        r = selfupdate._run([py, "-m", "py_compile", full], cwd=SERVER_DIR, timeout=60)
        if not r["ok"]:
            raise RuntimeError("py_compile failed for " + os.path.basename(full) + ": " + r["err"][:300])
    for full in changed:
        if not os.path.exists(full):
            continue
        mod = os.path.splitext(os.path.basename(full))[0]
        r = selfupdate._run([py, "-c", "import " + mod + "; print(" + mod + ".__file__)"], cwd=SERVER_DIR, timeout=60)
        if not r["ok"]:
            raise RuntimeError("import failed for " + mod + ": " + r["err"][:300])
        got = (r["out"] or "").strip().replace("\\", "/").lower()
        want = full.replace("\\", "/").lower()
        if got != want:
            raise RuntimeError("import check for " + mod + " loaded the wrong file: " + (r["out"] or "").strip()[:150])
    for mod in ("app", "commands"):
        full = os.path.join(SERVER_DIR, mod + ".py")
        r = selfupdate._run([py, "-c", "import " + mod + "; print(" + mod + ".__file__)"], cwd=SERVER_DIR, timeout=60)
        if not r["ok"]:
            raise RuntimeError("entry point import failed for " + mod + ": " + r["err"][:300])
        got = (r["out"] or "").strip().replace(chr(92), "/").lower()
        want = full.replace(chr(92), "/").lower()
        if got != want:
            raise RuntimeError("entry point import for " + mod + " loaded the wrong file: " + (r["out"] or "").strip()[:150])


def _voice_mode():
    try:
        with open(os.path.join(DATA, "voice-mode.json"), encoding="utf-8-sig") as f:
            return json.load(f).get("mode", "")
    except Exception:
        return ""


def _smoke_test():
    for path in ("/api/health", "/api/version"):
        try:
            with urllib.request.urlopen("http://127.0.0.1:8002" + path, timeout=30) as resp:
                json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            raise RuntimeError("smoke test failed for " + path + ": " + str(e)[:200])
    return "smoke-ok"


def _run_tests():
    if _voice_mode() == "live":
        _log("HARNESS-SKIPPED voice mode is live (harness self-heal would start the old listener and drop the live call); running smoke suite instead")
        return {"harness": "skipped-voice-live", "smoke": _smoke_test()}
    script = os.path.join(BASE, "tests", "test-all.ps1")
    r = selfupdate._run(["powershell", "-ExecutionPolicy", "Bypass", "-File", script], timeout=900)
    out = (r["out"] + "\n" + r["err"]).strip()
    m = re.search(r"SUMMARY: PASS=(\d+) FAIL=(\d+)", out)
    if not m:
        raise RuntimeError("harness produced no SUMMARY line; output tail: " + out[-300:])
    fails = int(m.group(2))
    _log("HARNESS PASS=" + m.group(1) + " FAIL=" + m.group(2))
    if fails > 0:
        raise RuntimeError("harness FAIL=" + str(fails))
    return {"harness": "pass=" + m.group(1)}


def _commit_push(files, description):
    rels = []
    for full in files:
        rels.append(os.path.relpath(full, BASE).replace(os.sep, "/"))
    r = selfupdate._run([GIT, "add"] + rels, cwd=BASE, timeout=60)
    if not r["ok"]:
        raise RuntimeError("git add failed: " + r["err"][:200])
    msg = "selfcode: " + _slug(description)
    r = selfupdate._run([GIT, "commit", "-m", msg], cwd=BASE, timeout=60)
    if not r["ok"]:
        raise RuntimeError("git commit failed: " + r["err"][:200])
    r = selfupdate._run([GIT, "rev-parse", "HEAD"], cwd=BASE, timeout=30)
    head = r["out"].strip()
    r = selfupdate._run([GIT, "push", "origin", "main"], cwd=BASE, timeout=120)
    if not r["ok"]:
        raise RuntimeError("git push failed: " + r["err"][:200])
    return head


def add_feature(description):
    description = (description or "").strip()
    if not description:
        return {"ok": False, "error": "empty description"}
    _log("ADD-FEATURE " + description)
    if os.path.exists(RUNNING_PATH):
        return {"ok": False, "error": "another self-code job is already running"}
    try:
        with open(RUNNING_PATH, "w", encoding="utf-8") as f:
            f.write(description)
    except Exception as e:
        return {"ok": False, "error": "cannot create running flag: " + str(e)}
    try:
        last_error = ""
        for attempt in (1, 2):
            state = {"changed": [], "created": [], "originals": {}}
            try:
                reply, model = _ask_brain(_build_prompt(description, last_error))
                plan = _parse_reply(reply)
                _log("PLAN model=" + model + " files=" + str(len(plan.get("files", []) or [])) + " edits=" + str(len(plan.get("edits", []) or [])))
                _check_conflicts(plan)
                state = _apply(plan, state)
                _compile_check(state["changed"])
                test_result = _run_tests()
                head = _commit_push(state["changed"], description)
                _log("COMMITTED " + head)
                return {"ok": True, "files": [os.path.relpath(p, BASE) for p in state["changed"]], "commit": head, "model": model, "tests": test_result}
            except Exception as e:
                last_error = str(e)[:500]
                _log("ATTEMPT-" + str(attempt) + "-FAILED " + last_error)
                _rollback(state)
        return {"ok": False, "error": "gave up after 2 attempts: " + last_error}
    finally:
        try:
            if os.path.exists(RUNNING_PATH):
                os.remove(RUNNING_PATH)
        except Exception:
            pass
