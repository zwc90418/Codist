"""在全新临时仓里复验 next 的阶段与三轴（不碰真仓库）。"""

import json
import pathlib
import subprocess
import sys
import tempfile

env = {
    "PYTHONPATH": str(pathlib.Path("src").resolve()),
    "PYTHONIOENCODING": "utf-8",
    "SYSTEMROOT": "C:\\Windows",
    "PATH": "C:\\Windows\\System32",
}

with tempfile.TemporaryDirectory() as tmp:
    root = pathlib.Path(tmp)
    (root / "ledger").mkdir()
    proc = subprocess.run(
        [sys.executable, "-X", "utf8", "-m", "codist.next", "--json"],
        cwd=root, capture_output=True, text=True, encoding="utf-8", env=env,
    )
    print("exit", proc.returncode)
    print(proc.stdout.strip()[:600])
    print(proc.stderr.strip()[:300])

    proc = subprocess.run(
        [sys.executable, "-X", "utf8", "-m", "codist.next", "--preflight", "--json"],
        cwd=root, capture_output=True, text=True, encoding="utf-8", env=env,
    )
    print("preflight exit", proc.returncode)
    print(proc.stdout.strip()[:600])
