# -*- coding: utf-8 -*-
"""情報台啟動器（ASCII 檔名，給 bat 叫）。

先重出料與色，8765 沒人聽就自己把策略庫伺服開起來，再用 Edge 的獨立視窗開情報台
（沒有網址列、沒有分頁，工作列上自己一顆）。找不到 Edge 就用預設瀏覽器。
"""
import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VAULT = ROOT / "戰略策略庫"
URL = "http://127.0.0.1:8765/tai.html"


def listening(port=8765):
    with socket.socket() as s:
        s.settimeout(0.4)
        return s.connect_ex(("127.0.0.1", port)) == 0


def main():
    subprocess.call([sys.executable, "-X", "utf8", str(VAULT / "web" / "_tai_build.py")])
    if not listening():
        flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
        subprocess.Popen([sys.executable, "-u", str(VAULT / "serve.py")], cwd=str(VAULT), creationflags=flags)
        for _ in range(60):
            if listening():
                break
            time.sleep(0.25)
    edge = [Path(p) / "Microsoft/Edge/Application/msedge.exe" for p in (r"C:\Program Files (x86)", r"C:\Program Files")]
    exe = next((e for e in edge if e.is_file()), None)
    if exe:
        subprocess.Popen([str(exe), f"--app={URL}", "--window-size=1600,960"])
    else:
        webbrowser.open(URL)
    print("Intel desk:", URL)


if __name__ == "__main__":
    main()
