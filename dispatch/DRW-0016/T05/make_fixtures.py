"""DRW-0016/T05 夹具生成器：``tests/fixtures/audit/stale-prd/``（D-03）。

图纸 T05 的 C-02 要求：**计划工作稿的 pin 与账本已注册版本不一致时**，
``codist.milestones check --root tests/fixtures/audit/stale-prd`` 必须退 2。

夹具构造的是 B5 的真实场景（不是随手编一个坏 JSON）：

- ``prd/PRD-0001.md`` 是 **rev2**（用户先改 PRD 再划里程碑）；
- ``docs/MILESTONES.draft.md`` 的 ``prd{id,rev,hash}`` 与这份 rev2 工作稿逐字吻合
  ——**旧判据（计划 vs 工作稿）会放行**；
- 账本里只注册了 **rev1**（哈希是 rev1 的内容），所以 rev2 从未注册。

另带一份账本不可读的变体 ``stale-prd-ledger-broken/``：保留 ``HEAD.json``、删掉
``current.jsonl``（半账本），``check`` 必须带码拒绝而不是绕过账本。

生成物一律是**数据**，不读墙钟、不写真实 ``ledger/``；重跑幂等（整目录重建）。
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist.canonical import prd_hash  # noqa: E402
from codist.ledger_store import Ledger  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures" / "audit"
AT = "2026-11-08T00:00:00+08:00"
ARCH_HASH = "d" * 64


def prd_block(revision: int) -> dict:
    return {
        "schema": "codist/prd@2",
        "prd_id": "PRD-0001",
        "revision": revision,
        "title": "stale-prd 夹具",
        "goal": f"rev{revision}：工作稿只用于提出新版本，上游事实只认账本",
        "requirements": [
            {
                "req_id": "REQ-01",
                "statement": "下游只认自己引用的那一版注册登记。",
                "origin": "user",
                "acceptance": ["AC-01"],
            },
            {
                "req_id": "REQ-02",
                "statement": "工作稿与已注册版本不一致即拒。",
                "origin": "user",
                "acceptance": ["AC-02"],
            },
        ],
        "acceptance": [
            {
                "ac_id": "AC-01",
                "criterion": "一致放行。",
                "verify": {"kind": "command", "cmd": "{python} -m unittest", "expect_exit": 0},
            },
            {
                "ac_id": "AC-02",
                "criterion": "不一致即拒。",
                "verify": {"kind": "command", "cmd": "{python} -m unittest", "expect_exit": 0},
            },
        ],
    }


def plan_block(draft_hash: str, revision: int) -> dict:
    return {
        "schema": "codist/milestones@2",
        "prd": {"id": "PRD-0001", "rev": revision, "hash": draft_hash},
        "arch": {"id": "ARCH-0001", "rev": 1, "hash": ARCH_HASH},
        "scale_hint": {
            "mode": "na",
            "derived_count": 1,
            "rationale": "夹具只有一个里程碑，按 na 模式不推导个数",
        },
        "milestones": [
            {
                "id": "M1",
                "title": "夹具里程碑",
                "after": [],
                "from_state": "PRD rev2 工作稿",
                "to_state": "只认账本里已注册的那一版",
                "req_refs": ["REQ-01", "REQ-02"],
            }
        ],
    }


def prd_markdown(block: dict) -> str:
    return ("# stale-prd 夹具\n\n正文只解释，不是契约。\n\n```codist-prd\n"
            + json.dumps(block, ensure_ascii=False, indent=2) + "\n```\n")


def plan_markdown(block: dict) -> str:
    return ("# 划分\n\n```codist-milestones\n"
            + json.dumps(block, ensure_ascii=False, indent=2) + "\n```\n")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def build(target: Path, *, half_ledger: bool) -> dict:
    shutil.rmtree(target, ignore_errors=True)
    rev1, rev2 = prd_block(1), prd_block(2)
    # 工作稿是 rev2；账本只注册 rev1，且注册的是 rev1 的内容哈希。
    write_text(target / "prd" / "PRD-0001.md", prd_markdown(rev2))
    write_text(target / "docs" / "MILESTONES.draft.md",
               plan_markdown(plan_block(prd_hash(rev2), 2)))
    ledger = Ledger(target)
    ledger.append(
        "prd.registered",
        {"role": "validator", "id": "codist.prd"},
        {"kind": "prd", "id": "PRD-0001", "rev": 1},
        {
            "prd_id": "PRD-0001",
            "revision": 1,
            "prd_hash": prd_hash(rev1),
            "digest": prd_hash(rev1),
            "title": "stale-prd 夹具",
            "req_count": 2,
            "ac_count": 2,
            "confirmed_by": "agent",
            "confirmed_at": AT,
        },
        at=AT,
    )
    ledger.append(
        "arch.registered",
        {"role": "validator", "id": "codist.arch"},
        {"kind": "arch", "id": "ARCH-0001", "rev": 1},
        {
            "arch_id": "ARCH-0001",
            "revision": 1,
            "arch_hash": ARCH_HASH,
            "prd": {"id": "PRD-0001", "rev": 1, "hash": prd_hash(rev1)},
        },
        at=AT,
    )
    if half_ledger:
        ledger.path.unlink()
    # 夹具不带运行时锁：``.lock`` 是 append 的副产物，不是数据。
    ledger.lock_path.unlink(missing_ok=True)
    return {
        "target": target.relative_to(ROOT).as_posix(),
        "draft_rev": 2,
        "draft_hash": prd_hash(rev2),
        "registered_revs": [1],
        "registered_hash": prd_hash(rev1),
        "half_ledger": half_ledger,
    }


def main() -> int:
    payload = {
        "stale-prd": build(FIXTURES / "stale-prd", half_ledger=False),
        "stale-prd-ledger-broken": build(
            FIXTURES / "stale-prd-ledger-broken", half_ledger=True),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
