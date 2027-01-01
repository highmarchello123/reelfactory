"""Startet ReelFactory als kleine Windows-App: Server unsichtbar im Hintergrund, Oberfläche im eigenen Fenster."""
import os
import subprocess
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
URL = "http://127.0.0.1:8420"


def running():
    try:
        urllib.request.urlopen(URL, timeout=1)
        return True
    except OSError:
        return False


def main():
    if not running():
        (ROOT / "data").mkdir(exist_ok=True)
        log = open(ROOT / "data" / "server.log", "a", encoding="utf-8")
        # CREATE_NO_WINDOW: Blender und FFmpeg erben die unsichtbare Konsole, nichts blitzt auf
        subprocess.Popen([str(ROOT / ".venv" / "Scripts" / "python.exe"), "-m", "reelfactory", "serve"], cwd=ROOT,
                         stdout=log, stderr=log, env={**os.environ, "PYTHONUTF8": "1"},
                         creationflags=subprocess.CREATE_NO_WINDOW)
        for _ in range(60):
            if running():
                break
            time.sleep(0.5)
    for tail in (r"Google\Chrome\Application\chrome.exe", r"Microsoft\Edge\Application\msedge.exe"):
        for base in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
            exe = Path(os.environ.get(base, "")) / tail
            if exe.is_file():
                subprocess.Popen([str(exe), f"--app={URL}", "--window-size=1250,900"])
                return
    webbrowser.open(URL)


if __name__ == "__main__":
    main()
