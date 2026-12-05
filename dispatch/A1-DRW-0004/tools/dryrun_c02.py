"""Run T05/C-02 in a repository copy that has the rev6 placeholder.

The real repository deliberately has no placeholder/review record until the
review phase; this copy only exists to prove the entrypoint command itself.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DRAWING = ROOT / "drawings" / "DRW-0004.md"
OUT = ROOT / "dispatch" / "A1-DRW-0004" / "run" / "dryrun" / "T05-C-02.out"


def parse_block() -> dict:
    text = DRAWING.read_text(encoding="utf-8")
    start = text.index("```codist-drawing")
    end = text.index("```", start + len("```codist-drawing"))
    return json.loads(text[start + len("```codist-drawing"):end])


def main() -> int:
    import hashlib

    block = parse_block()
    digest = hashlib.sha256(
        json.dumps(
            {key: value for key, value in block.items() if key != "confirmation"},
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "repo"
        copy.mkdir()
        for name in ("prd", "drawings", "docs", "ledger", "arch", "tests", "src", "reviews"):
            shutil.copytree(
                ROOT / name, copy / name,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".lock", "*.tmp"),
            )
        shutil.copytree(ROOT / "dispatch" / "DRW-0004", copy / "dispatch" / "DRW-0004")
        if str(ROOT / "src") not in sys.path:
            sys.path.insert(0, str(ROOT / "src"))
        from codist.review_placeholder import make_placeholder

        placeholder = make_placeholder(
            "drawing",
            "DRW-0004",
            6,
            digest,
            reason="T05/C-02 入口 e2e 需要一份占位才能越过 E_PLACEHOLDER_MISSING；只在副本上存在。",
            target_milestone="M2",
            created_by="supervisor",
            at="2026-11-18T00:08:00+08:00",
        )
        (copy / "reviews" / "DRW-0004.rev6.placeholder.json").write_text(
            json.dumps(placeholder, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        env = dict(os.environ, PYTHONPATH=str(copy / "src"), PYTHONIOENCODING="utf-8")
        result = subprocess.run(
            [sys.executable, "-m", "codist.drawing", "check", "--stage", "list",
             "drawings/DRW-0004.md"],
            cwd=copy, env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=120,
        )
        output = (result.stdout or "") + (result.stderr or "")
        OUT.write_text(
            "cmd: {python} -m codist.drawing check --stage list drawings/DRW-0004.md\n"
            f"mapped-cwd: {copy}（仓库副本；仅副本带 rev6 占位）\n"
            f"exit: {result.returncode}\n{output}\n",
            encoding="utf-8", newline="\n",
        )
        print(f"exit={result.returncode}")
        print(output)
        return 0 if result.returncode == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
