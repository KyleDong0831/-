# -*- coding: utf-8 -*-
"""一鍵跑書與料櫃，印總結，再開三個頁。

  py -3 -X utf8 open_xitong.py
  py -3 -X utf8 open_xitong.py --不開

每步是子行程：sys.executable -X utf8。腳本不在就印「跳過」並繼續。
exit 非 0 記紅，仍照跑到底再印總結。綠紅只認 exit code。
"""
from __future__ import annotations

import io
import os
import subprocess
import sys
import time
import unicodedata
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# 已發的系統學畫面。
ARTIFACT_已發 = "https://claude.ai/artifact/JFkFKC5qrRgysstW7jUoyg"
# 接棒頁 Artifact 網址。調曹補上後，把空字串換成 https URL。
ARTIFACT_接棒 = ""

STEPS: list[tuple[str, list[str]]] = [
    ("中國系統學/_書.py", ["出"]),
    ("戰略策略庫/系統學/_系.py", ["驗"]),
    ("戰略策略庫/系統學/_系.py", ["驗庫"]),
    ("戰略策略庫/系統學/_系.py", ["出"]),
    ("戰略策略庫/系統學/_人索.py", []),
    ("戰略策略庫/系統學/_連.py", []),
    ("戰略策略庫/系統學/_證.py", []),
    ("戰略策略庫/系統學/_文索.py", []),
    ("戰略策略庫/系統學/_頁.py", []),
    ("中國系統學/_總庫.py", ["出"]),
    ("中國系統學/_接棒頁.py", []),
    ("中國系統學/_測.py", []),
]

PAGES = [
    "中國系統學/中國系統學.html",
    "戰略策略庫/系統學/系統學.html",
    "中國系統學/_庫/接棒.html",
]


def disp_width(s: str) -> int:
    n = 0
    for ch in s:
        n += 2 if unicodedata.east_asian_width(ch) in ("F", "W") else 1
    return n


def pad(s: str, width: int) -> str:
    return s + " " * max(0, width - disp_width(s))


def cmd_text(rel: str, args: list[str]) -> str:
    return rel if not args else f"{rel} {' '.join(args)}"


def line_is_printed_red(line: str) -> bool:
    return line.lstrip().startswith("紅")


def run_step(rel: str, args: list[str]) -> dict:
    label = cmd_text(rel, args)
    path = ROOT / rel
    if not path.is_file():
        print(f"跳過  {label}", flush=True)
        return {"cmd": label, "state": "跳過", "sec": 0.0, "code": None, "printed_red": 0}

    argv = [sys.executable, "-X", "utf8", "-u", str(path), *args]
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    print(f"\n---- {label}", flush=True)
    t0 = time.perf_counter()
    printed = 0
    code = 1
    try:
        proc = subprocess.Popen(
            argv,
            cwd=str(ROOT),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        reader = io.TextIOWrapper(proc.stdout, encoding="utf-8", errors="replace", newline="")
        for line in reader:
            sys.stdout.write(line)
            if line_is_printed_red(line):
                printed += 1
        reader.close()
        code = proc.wait()
    except OSError as e:
        print(f"起行程失敗 {e}", flush=True)
        code = 1
    sec = time.perf_counter() - t0
    state = "綠" if code == 0 else "紅"
    print(f"---- {label}  {state}  exit {code}  {sec:.1f}s  印紅 {printed}", flush=True)
    return {"cmd": label, "state": state, "sec": sec, "code": code, "printed_red": printed}


def print_summary(rows: list[dict]) -> None:
    print("\n==== 總結 ====", flush=True)
    body = []
    for i, r in enumerate(rows, 1):
        body.append((str(i), r["cmd"], r["state"], f"{r['sec']:.1f}"))
    headers = ("步", "命令", "態", "秒")
    widths = [disp_width(h) for h in headers]
    for row in body:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], disp_width(cell))
    print("  ".join(pad(h, widths[i]) for i, h in enumerate(headers)), flush=True)
    for row in body:
        print("  ".join(pad(c, widths[i]) for i, c in enumerate(row)), flush=True)
    n_green = sum(1 for r in rows if r["state"] == "綠")
    n_red = sum(1 for r in rows if r["state"] == "紅")
    n_skip = sum(1 for r in rows if r["state"] == "跳過")
    print(f"計 綠 {n_green}  紅 {n_red}  跳過 {n_skip}", flush=True)
    notes = [f"{i}={r['printed_red']}" for i, r in enumerate(rows, 1) if r["printed_red"]]
    if notes:
        print("印紅（行首為紅，exit 另計） " + " ".join(notes), flush=True)
    else:
        print("印紅（行首為紅，exit 另計） 0", flush=True)


def print_artifacts() -> None:
    print(f"Artifact 已發 {ARTIFACT_已發}", flush=True)
    if ARTIFACT_接棒:
        print(f"Artifact 接棒 {ARTIFACT_接棒}", flush=True)
    else:
        print("Artifact 接棒 常數 ARTIFACT_接棒 未填，等調曹補", flush=True)


def open_pages(no_open: bool) -> None:
    if no_open:
        print("旗標 --不開，不彈瀏覽器", flush=True)
        return
    for rel in PAGES:
        path = ROOT / rel
        if not path.is_file():
            print(f"頁不在，未開 {rel}", flush=True)
            continue
        webbrowser.open(path.resolve().as_uri())
        print(f"開 {rel}", flush=True)


def main(argv: list[str]) -> int:
    if any(a in ("-h", "--help") for a in argv):
        print("用法: py -3 -X utf8 open_xitong.py [--不開]")
        return 0
    bad = [a for a in argv if a != "--不開"]
    if bad:
        print("不用的參數 " + " ".join(bad))
        print("用法: py -3 -X utf8 open_xitong.py [--不開]")
        return 2
    rows = [run_step(rel, args) for rel, args in STEPS]
    print_summary(rows)
    print_artifacts()
    open_pages("--不開" in argv)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main(sys.argv[1:]))
