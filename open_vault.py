# -*- coding: utf-8 -*-
"""ASCII 檔名啟動器。bat 不要直接 cd 進中文資料夾。"""
import subprocess
import sys
from pathlib import Path

serve = Path(__file__).resolve().parent / "戰略策略庫" / "serve.py"
raise SystemExit(subprocess.call([sys.executable, "-u", str(serve)]))
