import json
import os
import subprocess
import urllib.request


def _decode(data):
    if isinstance(data, str):
        return data
    if data.startswith(b"\xff\xfe") or data.startswith(b"\xfe\xff") or b"\x00" in data:
        try:
            return data.decode("utf-16")
        except Exception:
            pass
    return data.decode("utf-8", "replace")


def run_windows(command, timeout=30):
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            capture_output=True, timeout=timeout,
        )
        return {
            "ok": proc.returncode == 0,
            "stdout": _decode(proc.stdout).strip(),
            "stderr": _decode(proc.stderr).strip(),
            "returncode": proc.returncode,
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "stdout": "", "stderr": "Command timed out after " + str(timeout) + " seconds.", "returncode": -1}
    except Exception as e:
        return {"ok": False, "stdout": "", "stderr": str(e), "returncode": -1}


def run_kali(command, timeout=30):
    wrapped = "cd " + chr(34) + "$HOME" + chr(34) + "; " + command
    try:
        proc = subprocess.run(
            ["wsl", "-d", "kali-linux", "-u", "kali", "bash", "-c", wrapped],
            capture_output=True, timeout=timeout,
        )
        return {
            "ok": proc.returncode == 0,
            "stdout": _decode(proc.stdout).strip(),
            "stderr": _decode(proc.stderr).strip(),
            "returncode": proc.returncode,
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "stdout": "", "stderr": "Command timed out after " + str(timeout) + " seconds.", "returncode": -1}
    except Exception as e:
        return {"ok": False, "stdout": "", "stderr": str(e), "returncode": -1}


def kali_status():
    try:
        proc = subprocess.run(["wsl", "-l", "-v"], capture_output=True, timeout=15)
        raw = _decode(proc.stdout) + _decode(proc.stderr)
        running = False
        for line in raw.splitlines():
            if "kali-linux" in line and "Running" in line:
                running = True
        probe = run_kali("echo ok", timeout=20)
        ok = running and probe.get("ok") and probe.get("stdout") == "ok"
        return {"ok": ok, "distro": "kali-linux", "running": running, "probe": probe, "raw": raw.strip()}
    except Exception as e:
        return {"ok": False, "distro": "kali-linux", "running": False, "probe": {"ok": False, "stdout": "", "stderr": str(e)}, "raw": ""}


def open_vscode(path):
    local_app_data = os.environ.get("LOCALAPPDATA", "")
    code = os.path.join(local_app_data, "Programs", "Microsoft VS Code", "Code.exe")
    if not os.path.exists(code):
        return {"ok": False, "path": path, "error": "VS Code not found at " + code}
    try:
        proc = subprocess.Popen([code, path])
        return {"ok": True, "path": path, "pid": proc.pid}
    except Exception as e:
        return {"ok": False, "path": path, "error": str(e)}


def chrome_tabs():
    url = "http://127.0.0.1:9222/json/list"
    try:
        req = urllib.request.Request(url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
        tabs = [{"id": t.get("id"), "title": t.get("title"), "url": t.get("url"), "type": t.get("type")} for t in data]
        return {"ok": True, "tabs": tabs, "count": len(tabs)}
    except Exception as e:
        return {"ok": False, "tabs": [], "count": 0, "error": "Chrome debugging port 9222 is not open: " + str(e)}

