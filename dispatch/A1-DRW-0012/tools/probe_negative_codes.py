"""给 4 条 unittest 型负例补「真码」直证（测试内部断言的码，stdout 不打印）。

在 %TEMP% 的一次性根里跑 CLI / Ledger API，输出码首行到 run/negatives/<id>.code.txt。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path("F:/codist")
WORK = Path(os.environ["TEMP"]) / "d12-neg"
OUT = REPO / "dispatch" / "A1-DRW-0012" / "run" / "negatives"


def cli(root: Path, *args: str) -> tuple[int, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    result = subprocess.run(
        [sys.executable, "-m", "codist.drawing", *args],
        cwd=root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    return result.returncode, (result.stdout or "") + (result.stderr or "")


def prepare_unregistered() -> Path:
    root = WORK / "close-cycle"
    if root.exists():
        import shutil

        shutil.rmtree(root)
    path = root / "drawings" / "DRW-9002.md"
    path.parent.mkdir(parents=True)
    body = json.dumps({"drawing_id": "DRW-9002", "revision": 1}, ensure_ascii=False)
    path.write_text(f"# fixture\n\n```codist-drawing\n{body}\n```\n", encoding="utf-8")
    return root


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    root = prepare_unregistered()

    code, body = cli(
        root,
        "close",
        str(root / "drawings" / "DRW-9002.md"),
        "--reason",
        "e2e",
        "--capability-ref",
        "e2e",
        "--root",
        str(root),
    )
    (OUT / "W-22.code.txt").write_text(
        f"exit={code}\n{body}", encoding="utf-8"
    )
    print("W-22", code, body.strip().splitlines()[0] if body.strip() else "")

    code, body = cli(
        root,
        "reopen",
        str(root / "drawings" / "DRW-9002.md"),
        "--reason",
        "e2e",
        "--approved-by",
        "operator",
        "--capability-ref",
        "e2e",
        "--scope",
        "T01",
        "--root",
        str(root),
    )
    (OUT / "W-23.code.txt").write_text(f"exit={code}\n{body}", encoding="utf-8")
    print("W-23", code, body.strip().splitlines()[0] if body.strip() else "")

    probe = REPO / "dispatch" / "A1-DRW-0012" / "tools" / "probe_codes.py"
    for edge, args in (
        ("W-20", ["skip"]),
        ("W-21", ["type"]),
    ):
        env = dict(os.environ)
        env["PYTHONPATH"] = str(REPO / "src")
        env["PYTHONIOENCODING"] = "utf-8"
        result = subprocess.run(
            [sys.executable, str(probe), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
        )
        (OUT / f"{edge}.code.txt").write_text(
            f"exit={result.returncode}\n{result.stdout}{result.stderr}", encoding="utf-8"
        )
        print(edge, result.returncode, (result.stdout or "").strip()[:120])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
