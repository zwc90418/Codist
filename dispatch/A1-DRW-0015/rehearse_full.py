"""在 %TEMP% 副本里写 rev3 占位并跑 --stage full（只读演练；不碰真实仓库账本）。

用法：py dispatch/A1-DRW-0015/rehearse_full.py <copy-root>
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist.drawing import read_document  # noqa: E402
from codist.drawing_schema import drawing_hash  # noqa: E402
from codist.review_placeholder import make_placeholder  # noqa: E402


def main(argv: list[str]) -> int:
    copy = Path(argv[1]).resolve()
    block, _ = read_document(copy / "drawings" / "DRW-0015.md")
    digest = drawing_hash(block)
    placeholder = make_placeholder(
        "drawing",
        "DRW-0015",
        3,
        digest,
        reason="A① 副本演练：只为验证 rev3 能过 --stage full；真实注册由督导在真账本做",
        target_milestone="M5",
        created_by="supervisor",
        at="2026-11-18T08:00:00+08:00",
    )
    path = copy / "reviews" / "DRW-0015.rev3.placeholder.json"
    path.write_bytes(
        (json.dumps(placeholder, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode(
            "utf-8"
        )
    )
    print("placeholder", path, "hash", digest)
    env = dict(__import__("os").environ)
    env["PYTHONPATH"] = str(copy / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    result = subprocess.run(
        [sys.executable, "-m", "codist.drawing", "check", "--stage", "full",
         "drawings/DRW-0015.md"],
        cwd=copy,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=600,
        check=False,
    )
    print("EXIT", result.returncode)
    print(result.stdout)
    print(result.stderr)
    (ROOT / "dispatch" / "A1-DRW-0015" / "run" / (
        argv[2] if len(argv) > 2 else "06-full-rehearsal.out"
    )).write_text(
        result.stdout + result.stderr, encoding="utf-8", newline="\n"
    )
    return 0 if result.returncode == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
