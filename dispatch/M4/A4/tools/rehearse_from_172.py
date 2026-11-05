"""在 172 基线的临时副本里演练“占位感知的过渡豁免”注册路径。

背景：督导已在真实仓库注册 DRW-0014（seq 173）。本脚本**只在 %TEMP% 副本**里
把账本、registry 与 DRW-0014 的注册产物回退到 `git HEAD`（172 条）的状态，再用
工作树里的 `prd_revision._m4_placeholder_waiver` + 占位跑一遍注册前校验：

    --stage list 期望 0        （豁免放行；不写账本）
    --stage full 期望 0        （写 1 条 drawing.validated → 副本 172 → 173）
    ledger verify --full 期望 0
    12 张旧图 --stage list 期望 12 × 0

真实仓库不动。
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(".").resolve()
CANDIDATE = ROOT / "dispatch" / "M4" / "A4" / "DRW-0014.candidate.md"
PLACEHOLDER = ROOT / "dispatch" / "M4" / "A4" / "registration" / "reviews" / "DRW-0014.rev1.placeholder.json"
IGNORE = shutil.ignore_patterns(".git", "__pycache__", "*.lock")


def run(args: list[str], cwd: Path) -> tuple[int, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(cwd / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    completed = subprocess.run(
        args, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace",
    )
    return completed.returncode, completed.stdout


def git_show(path: str) -> bytes:
    shown = subprocess.run(
        ["git", "show", f"HEAD:{path}"], cwd=ROOT,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    if shown.returncode != 0:
        raise RuntimeError(f"git show HEAD:{path} 失败：{shown.stderr.decode('utf-8', 'replace')}")
    return shown.stdout


def ledger_lines(root: Path) -> int:
    path = root / "ledger" / "current.jsonl"
    with path.open("rb") as handle:
        return sum(1 for _ in handle)


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    tmp = Path(tempfile.mkdtemp(prefix="m4a4-base172-"))
    try:
        for item in ROOT.iterdir():
            if item.name in {".git", "__pycache__"} or item.name.endswith(".lock"):
                continue
            target = tmp / item.name
            if item.is_dir():
                shutil.copytree(item, target, ignore=IGNORE)
            else:
                shutil.copy2(item, target)

        # 回退到 172 基线：账本、HEAD 与 drawings registry 取 git HEAD 的版本。
        ledger_text = git_show("ledger/current.jsonl")
        (tmp / "ledger" / "current.jsonl").write_bytes(ledger_text)
        last = json.loads(ledger_text.decode("utf-8").splitlines()[-1])
        (tmp / "ledger" / "HEAD.json").write_text(json.dumps({
            "first_seq": 1,
            "last_hash": last["hash"],
            "last_seq": last["seq"],
            "schema": "codist/ledger-head@1",
            "segment": "current.jsonl",
        }, ensure_ascii=False, sort_keys=True), encoding="utf-8", newline="\n")
        (tmp / "drawings" / "REGISTRY.json").write_bytes(git_show("drawings/REGISTRY.json"))
        for stale in ("DRW-0014.md", "DRW-0014.rev1.json"):
            (tmp / "drawings" / stale).unlink(missing_ok=True)
        (tmp / "drawings" / "DRW-0014.md").write_bytes(CANDIDATE.read_bytes())
        (tmp / "reviews").mkdir(exist_ok=True)
        (tmp / "reviews" / PLACEHOLDER.name).write_bytes(PLACEHOLDER.read_bytes())
        # 状态：HEAD 的台账副本 + 本图候选 + 占位；不写真实仓库。
        env = dict(os.environ)
        env["PYTHONPATH"] = str(tmp / "src")
        completed = subprocess.run(
            [sys.executable, "-m", "codist.ledger", "verify", "--full"],
            cwd=tmp, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace",
        )
        print(f"# 基线副本：ledger verify --full exit={completed.returncode}")
        print(completed.stdout.rstrip())

        print(f"# tmp={tmp}")
        print(f"# tmp ledger before={ledger_lines(tmp)}（git HEAD 基线）")
        for stage in ("list", "full"):
            code, output = run(
                [sys.executable, "-m", "codist.drawing", "check", "--stage", stage,
                 "drawings/DRW-0014.md"], tmp,
            )
            print(f"\n[cmd] py -m codist.drawing check --stage {stage} drawings/DRW-0014.md")
            print(f"[exit] {code}")
            print(output.rstrip())
        print(f"\n# tmp ledger after={ledger_lines(tmp)}")
        code, output = run(
            [sys.executable, "-m", "codist.ledger", "verify", "--full"], tmp)
        print(f"# 注册后 ledger verify --full exit={code}")
        print(output.rstrip())
        maybe = tmp / "ledger" / "current.jsonl"
        tail = json.loads(maybe.read_text(encoding="utf-8").splitlines()[-1])
        print(f"# last event: type={tail.get('type')} seq={tail.get('seq')} "
              f"drawing_id={(tail.get('payload') or {}).get('drawing_id')} "
              f"drawing_hash={(tail.get('payload') or {}).get('drawing_hash')}")

        old = sorted(p.name for p in (tmp / "drawings").glob("DRW-*.md")
                     if p.name != "DRW-0014.md")
        print(f"\n# 存量图 {len(old)} 张 --stage list：")
        for name in old:
            code, output = run(
                [sys.executable, "-m", "codist.drawing", "check", "--stage", "list",
                 f"drawings/{name}"], tmp)
            first = output.strip().splitlines()[0] if output.strip() else ""
            print(f"[{name}] exit={code} {first[:120]}")
        print(f"# real ledger lines={ledger_lines(ROOT)}（真实仓库未动）")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
