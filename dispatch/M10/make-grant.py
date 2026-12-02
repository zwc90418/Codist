"""通过 Python 直接构造 argv 记账，避免 PowerShell 吃掉 JSON 引号。

用法：py -X utf8 dispatch/M10/make-grant.py --kind historical_close --dry-run|--write
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = "dispatch/M9/historical-close/manifest.json"


def manifest_sha() -> str:
    import hashlib

    return hashlib.sha256((ROOT / MANIFEST).read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--kind", choices=("historical_close",), required=True)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()

    sha = manifest_sha()
    reason = json.dumps({
        "manifest_path": MANIFEST,
        "manifest_sha256": sha,
        "decision": "dispatch/M10/operator-authorizations.md 2026-11-30T08:09+08:00 操作员同意授权，一次 historical_close@1 绑定 21 图清单",
    }, ensure_ascii=False)
    block = json.loads((ROOT / "drawings" / "DRW-0048.md").read_text(encoding="utf-8").split("```codist-drawing\n", 1)[1].split("\n```", 1)[0])
    manifest = json.loads((ROOT / MANIFEST).read_text(encoding="utf-8"))
    ids = [row["drawing_id"] for row in manifest["drawings"]]
    scope = json.dumps({"kind": "historical_close@1", "drawing_ids": ids}, ensure_ascii=False)

    argv = [sys.executable, "-X", "utf8", "-m", "codist.grant", "record",
            "--role", "supervisor", "--actor-id", "codist.supervisor",
            "--capability-ref", "operator@2026-11-30T08:09+08:00:m10a-historical-close",
            "--reason", reason,
            "--object-kind", "arch", "--object-id", "ARCH-0001",
            "--revision", str(block["architecture"]["arch"]["revision"]),
            "--expires-at", "2026-12-31T23:59:59+08:00",
            "--scope", scope]
    print(json.dumps({"argv_tail": argv[3:], "manifest_sha256": sha, "count": len(ids)}, ensure_ascii=False, indent=2))
    if not args.write:
        print("preview only; add --write")
        return 0
    out = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True)
    sys.stdout.write(out.stdout)
    sys.stderr.write(out.stderr)
    return out.returncode


if __name__ == "__main__":
    raise SystemExit(main())
