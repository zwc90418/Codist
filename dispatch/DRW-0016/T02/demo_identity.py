"""T02 收据演示：签署身份绑定与越权留痕（可重跑，全部在临时根里跑真实 CLI）。

跑法（仓库根、任何 Python 3.12）：

    py -3 dispatch/DRW-0016/T02/demo_identity.py

它只写临时目录，不碰真实账本/PRD；输出粘进 ``receipt.md``。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from codist import prd, prd_schema  # noqa: E402
from codist.ledger_store import Ledger  # noqa: E402
from tests.support import sample_block, sample_markdown  # noqa: E402

AT = "2026-11-08T19:00:00+08:00"
AUTHORIZATION = "operator@2026-11-08T19:05:00+08:00:操作员授权 agent 代签本轮 PRD（演示）"


def run(*argv: str) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return subprocess.run(
        [sys.executable, "-m", *argv], cwd=str(ROOT), env=env,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=120, check=False,
    )


def fresh_root(tmp: str) -> tuple[Path, Path, dict]:
    root = Path(tmp) / "repo"
    root.mkdir()
    block = sample_block()
    block.pop("confirmation", None)
    path = root / "prd" / "PRD-0001.md"
    path.parent.mkdir(parents=True)
    path.write_text(sample_markdown(block), encoding="utf-8", newline="\n")
    return root, path, block


def events(root: Path, event_type: str) -> list[dict]:
    return [event for event in Ledger(root).verified_events()
            if event["type"] == event_type]


def main() -> int:
    print("## 1 默认 by=agent：confirmation 与账本 payload")
    with tempfile.TemporaryDirectory() as tmp:
        root, path, block = fresh_root(tmp)
        print("confirm exit:", run("codist.prd", "confirm", str(path), "--at", AT,
                                   "--root", str(root)).returncode)
        written, _ = prd.parse_document(path.read_text(encoding="utf-8"))
        print("confirmation:", json.dumps(written["confirmation"], ensure_ascii=False,
                                          sort_keys=True))
        print("register exit:", run("codist.prd", "register", str(path),
                                    "--root", str(root)).returncode)
        payload = events(root, "prd.registered")[0]["payload"]
        print("payload:", json.dumps(
            {key: payload[key] for key in ("schema", "confirmed_by", "confirmed_at",
                                           "validator")},
            ensure_ascii=False, sort_keys=True))
        check = run("codist.prd", "check", str(path), "--root", str(root))
        print("read-only check exit:", check.returncode)

    print()
    print("## 2 操作员显式授权代签：三个事实分开写")
    with tempfile.TemporaryDirectory() as tmp:
        root, path, block = fresh_root(tmp)
        result = run("codist.prd", "confirm", str(path), "--by", "agent",
                     "--authorized-by", AUTHORIZATION, "--at", AT, "--root", str(root))
        print("confirm exit:", result.returncode)
        written, _ = prd.parse_document(path.read_text(encoding="utf-8"))
        print("confirmation:", json.dumps(written["confirmation"], ensure_ascii=False,
                                          sort_keys=True))
        print("register exit:", run("codist.prd", "register", str(path),
                                    "--root", str(root)).returncode)
        payload = events(root, "prd.registered")[0]["payload"]
        print("payload:", json.dumps(
            {key: payload[key] for key in ("confirmed_by", "authorization", "validator")},
            ensure_ascii=False, sort_keys=True))

    print()
    print("## 3 手写 operator、无授权来源：check 拒 + 代签留痕")
    with tempfile.TemporaryDirectory() as tmp:
        root, path, block = fresh_root(tmp)
        block["confirmation"] = {"by": "operator", "at": AT,
                                 "digest": prd_schema.confirmation_hash(block)}
        path.write_text(sample_markdown(block), encoding="utf-8", newline="\n")
        check = run("codist.prd", "check", str(path), "--stage", "list",
                    "--root", str(root))
        print("check --stage list exit:", check.returncode)
        print("codes:", [item["code"] for item in json.loads(check.stdout)])
        attempt = run("codist.prd", "confirm", str(path), "--by", "operator",
                      "--at", AT, "--root", str(root))
        print("confirm --by operator exit:", attempt.returncode)
        denied = events(root, "capability.denied")
        print("capability.denied 事件条数:", len(denied))
        if denied:
            print("denied payload:", json.dumps(denied[0]["payload"],
                                                ensure_ascii=False, sort_keys=True))
            print("denied seq/at:", denied[0]["seq"], denied[0]["at"])

    print()
    print("## 4 非本人（supervisor）无授权代签：拒 + 留痕")
    with tempfile.TemporaryDirectory() as tmp:
        root, path, block = fresh_root(tmp)
        attempt = run("codist.prd", "confirm", str(path), "--by", "supervisor",
                      "--at", AT, "--root", str(root))
        print("confirm --by supervisor exit:", attempt.returncode)
        denied = events(root, "capability.denied")
        if denied:
            print("denied payload:", json.dumps(denied[0]["payload"],
                                                ensure_ascii=False, sort_keys=True))
        print("文件是否写入了 confirmation:",
              "confirmation" in json.loads(path.read_text(encoding="utf-8")
                                           .split("```codist-prd\n")[1]
                                           .split("\n```")[0]))

    print()
    print("## 5 评审记录门：stub / fail / 无时区各自被拒（arch 注册门）")
    from tests.test_arch_register import SAMPLE, write_arch, write_prd_registry
    from codist import review_placeholder
    from codist.arch_schema import content_digest

    digest = content_digest(SAMPLE)
    cases = {
        "stub（只有 conclusion）": {
            "schema": "codist/prd-review@1",
            "artifact": {"kind": "arch", "id": "ARCH-0001", "rev": 1, "hash": digest},
            "conclusion": "pass",
        },
        "结论 fail": {
            "schema": "codist/prd-review@1",
            "artifact": {"kind": "arch", "id": "ARCH-0001", "rev": 1, "hash": digest},
            "conclusion": "fail",
            "reviewer": {"id": "codex-independent-r8", "role": "independent-reviewer",
                         "independence_declared": True},
            "at": AT,
            "scope": {"requirements": ["REQ-01"], "acceptance": ["AC-01"]},
        },
        "at 不带时区": {
            "schema": "codist/prd-review@1",
            "artifact": {"kind": "arch", "id": "ARCH-0001", "rev": 1, "hash": digest},
            "conclusion": "pass",
            "reviewer": {"id": "codex-independent-r8", "role": "independent-reviewer",
                         "independence_declared": True},
            "at": "2026-11-08T19:00:00",
            "scope": {"requirements": ["REQ-01"], "acceptance": ["AC-01"]},
        },
    }
    for label, record in cases.items():
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            write_prd_registry(root)
            arch = write_arch(root, SAMPLE)
            target = review_placeholder.review_path(root, "ARCH-0001", 1)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8")
            result = run("codist.arch", "register", str(arch), "--root", str(root))
            codes = [line.split()[0] for line in result.stdout.splitlines()
                     if line and line[0] == "E"]
            print(f"{label}: exit={result.returncode} codes={codes} "
                  f"arch.registered={len(events(root, 'arch.registered'))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
