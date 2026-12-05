"""只读：按机器块的 wiring.negative 逐条实跑，打印 exit 与出现的拒绝码。

用法：py dispatch/A1-DRW-0013/tools/run_negatives.py [--block PATH] [--out DIR]
不写仓库其它路径，只把原始输出落到指定目录（默认 dispatch/A1-DRW-0013/run/negatives）。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BLOCK = ROOT / "drawings" / "DRW-0013.md"
CODE_RE = re.compile(r"\b[EW]_[A-Z0-9_]+\b")


def block_of(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    marker = "```codist-drawing\n"
    start = text.index(marker) + len(marker)
    end = text.index("\n```", start)
    return json.loads(text[start:end])


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--block", default=str(BLOCK))
    parser.add_argument("--out", default=str(ROOT / "dispatch/A1-DRW-0013/run/negatives"))
    parser.add_argument("--only", default="")
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    block = block_of(Path(args.block))
    want = set(args.only.split(",")) if args.only else None

    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    rows = []
    for index, edge in enumerate(block["architecture"]["wiring"]):
        edge_id = edge["id"]
        if want is not None and edge_id not in want:
            continue
        negative = edge["negative"]
        command = negative["cmd"].replace("{python}", "py")
        proc = subprocess.run(
            command, cwd=ROOT, shell=True, capture_output=True, text=True,
            encoding="utf-8", errors="replace", env=env,
        )
        text = (proc.stdout or "") + (proc.stderr or "")
        codes = sorted(set(CODE_RE.findall(text)))
        row = {
            "edge": edge_id,
            "to": edge["to"],
            "cmd": negative["cmd"],
            "expect_exit": negative.get("expect_exit"),
            "exit": proc.returncode,
            "declared_code": negative.get("error_code"),
            "codes": codes,
            "first_line": next((line.strip() for line in text.splitlines() if line.strip()), ""),
        }
        (out / f"{edge_id}.out").write_text(
            f"CMD: {negative['cmd']}\nEXIT: {proc.returncode}\n--- stdout ---\n"
            f"{proc.stdout}\n--- stderr ---\n{proc.stderr}\n",
            encoding="utf-8", newline="\n",
        )
        rows.append(row)
        print(json.dumps(row, ensure_ascii=False))
    (out / "summary.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
