import json
import os
import shutil
import subprocess
import time
from datetime import datetime


def base_dir():
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def data_dir():
    folder = os.path.join(base_dir(), "data")
    os.makedirs(folder, exist_ok=True)
    return folder


def marker_path():
    return os.path.join(data_dir(), "selfupdate.json")


def git_exe():
    found = shutil.which("git")
    if found:
        return found
    for candidate in [
        "C:\\Program Files\\Git\\bin\\git.exe",
        "C:\\Program Files\\Git\\cmd\\git.exe",
    ]:
        if os.path.exists(candidate):
            return candidate
    return "git"


def _run(cmd, cwd=None, timeout=60):
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return {"ok": r.returncode == 0, "out": r.stdout.strip(), "err": r.stderr.strip(), "code": r.returncode}
    except Exception as e:
        return {"ok": False, "out": "", "err": str(e), "code": -1}


def git_head():
    r = _run([git_exe(), "rev-parse", "HEAD"], cwd=base_dir())
    return r["out"] if r["ok"] else ""


def _listener_processes():
    ps = "Get-CimInstance Win32_Process -Filter \"Name = 'python.exe'\" | Where-Object { $_.CommandLine -like '*listener.py*' } | Select-Object ProcessId,ParentProcessId | ConvertTo-Json"
    r = _run(["powershell", "-NoProfile", "-Command", ps], timeout=30)
    if not r["ok"] or not r["out"]:
        return []
    try:
        data = json.loads(r["out"])
    except Exception:
        return []
    if isinstance(data, dict):
        return [data]
    if isinstance(data, list):
        return data
    return []


def listener_parent_pids():
    procs = _listener_processes()
    ids = {p.get("ProcessId") for p in procs}
    parents = [p.get("ProcessId") for p in procs if p.get("ParentProcessId") not in ids]
    return sorted([p for p in parents if p])


def listener_alive():
    return len(listener_parent_pids()) > 0


def health_check():
    parents = listener_parent_pids()
    disk = shutil.disk_usage("E:\\")
    return {
        "server_ok": True,
        "listener_alive": len(parents) > 0,
        "listener_parents": parents,
        "disk_free_gb": round(disk.free / (1024 ** 3), 2),
        "git_head": git_head(),
    }


def _launch_listener():
    script = os.path.join(base_dir(), "scripts", "start-voice.ps1")
    subprocess.Popen(
        ["powershell", "-ExecutionPolicy", "Bypass", "-File", script],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
    )


def self_heal():
    checked = health_check()
    actions = []
    notes = ["The server cannot restart itself - the watchdog (E:\\Jarvis\\scripts\\jarvis-watchdog.ps1) restarts the server when it is down."]
    ok = True
    if not checked["listener_alive"]:
        _launch_listener()
        actions.append("Voice listener was dead - restarted via start-voice.ps1.")
        time.sleep(5)
        if listener_alive():
            actions.append("Voice listener verified alive after restart.")
            checked = health_check()
        else:
            ok = False
            actions.append("Voice listener restart attempted but no listener process found after 5 seconds.")
    if checked["disk_free_gb"] < 1:
        ok = False
        notes.append("Disk free on E: is below 1 GB.")
    return {"ok": ok, "checked": checked, "actions": actions, "notes": notes}


def read_marker():
    path = marker_path()
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            return json.load(f)
    except Exception:
        return None


def write_marker(data):
    with open(marker_path(), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def _launch_restart(old_head):
    script = os.path.join(base_dir(), "scripts", "jarvis-restart-server.ps1")
    subprocess.Popen(
        ["powershell", "-ExecutionPolicy", "Bypass", "-File", script, "-OldHead", old_head],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
    )


def self_update():
    marker = read_marker()
    if marker and marker.get("status") == "rolled_back":
        result = {"updated": False, "rolled_back": True, "error": marker.get("error", ""), "head": git_head()}
        marker["status"] = "reported"
        write_marker(marker)
        return result
    if marker and marker.get("status") == "restarting":
        started = marker.get("started_at", "")
        try:
            age = (datetime.now().astimezone() - datetime.fromisoformat(started)).total_seconds()
        except Exception:
            age = 9999
        if age < 300:
            return {"updated": True, "restart": "in_progress", "head": marker.get("new_head", ""), "note": "A restart is already in progress."}
    old_head = git_head()
    if not old_head:
        return {"updated": False, "head": "", "error": "Could not read current git head."}
    fetch = _run([git_exe(), "fetch", "origin"], cwd=base_dir(), timeout=120)
    if not fetch["ok"]:
        return {"updated": False, "head": old_head, "error": "git fetch failed: " + fetch["err"]}
    remote = _run([git_exe(), "rev-parse", "origin/main"], cwd=base_dir())
    new_remote = remote["out"] if remote["ok"] else ""
    if not new_remote:
        return {"updated": False, "head": old_head, "error": "Could not read origin/main: " + remote["err"]}
    ahead = _run([git_exe(), "rev-list", "--count", "HEAD..origin/main"], cwd=base_dir())
    if ahead["ok"] and ahead["out"] == "0":
        return {"updated": False, "head": old_head, "reason": "already up to date"}
    dirty = _run([git_exe(), "status", "--porcelain"], cwd=base_dir())
    tracked_dirty = [line for line in dirty["out"].splitlines() if line and not line.startswith("??")]
    if tracked_dirty:
        return {"updated": False, "head": old_head, "error": "Working tree has uncommitted changes to tracked files - update refused."}
    pull = _run([git_exe(), "pull", "--ff-only"], cwd=base_dir(), timeout=120)
    if not pull["ok"]:
        return {"updated": False, "head": old_head, "error": "git pull failed: " + pull["err"]}
    new_head = git_head()
    venv_py = os.path.join(base_dir(), ".venv", "Scripts", "python.exe")
    backend = os.path.join(base_dir(), "backend")
    compiled = _run([venv_py, "-m", "compileall", "-q", backend], cwd=base_dir(), timeout=120)
    if not compiled["ok"]:
        _run([git_exe(), "reset", "--hard", old_head], cwd=base_dir())
        return {"updated": False, "rolled_back": True, "head": git_head(), "error": "py_compile failed after pull, rolled back: " + compiled["err"]}
    write_marker({
        "status": "restarting",
        "old_head": old_head,
        "new_head": new_head,
        "started_at": datetime.now().astimezone().isoformat(),
    })
    _launch_restart(old_head)
    return {"updated": True, "head": new_head, "previous_head": old_head, "restart": "in_progress", "note": "Server is restarting - check GET /api/version in a few seconds."}
