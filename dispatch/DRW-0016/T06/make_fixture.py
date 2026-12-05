"""生成 ``tests/fixtures/audit/grant-channel/`` 的完整根（DRW-0016/T06）。

任务书说要“按 ``tests/fixtures/impact/lower-bound-bad/`` 的形状”补齐：
``prd/PRD-0001.rev1.json`` + ``prd/REGISTRY.json`` + ``arch/ARCH-0001.md`` +
``arch/impacts/…json`` + 自带 ``ledger/``。本脚本用仓里既有的夹具写法
（``tests/design_chain_support.py``、``codist.prd_registry``、``codist.ledger_store``）
生成，**不手拼 hash**：

- PRD 内容 hash 由 ``codist.canonical.prd_hash`` 算；
- ARCH 内容 hash 由 ``support.append_arch`` 用 ``content_digest`` 算并写事件；
- 影响面记录由 ``support.write_impact`` 用 ``make_record`` 生成；
- 账本哈希链由 ``Ledger.append`` 写，HEAD 由账本自己维护。

任务书写的第三个事件 ``arch.impact.recorded`` 在 ``codist.ledger_core.EVENT_TYPES``
里不存在（影响面记录是 ``arch/impacts/`` 下的文件，不是账本事件）。所以夹具只写
``prd.registered`` + ``arch.registered`` 两条事件，外加 impact 记录文件；不伪造
未登记的事件类型。

现有的 ``arch/grants/GRANT-001.json`` 原样保留（``scope.milestones`` 含 M6、未过期）。
整个夹具自带账本，绝不指向仓库根的真实 ``ledger/``。
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from codist import prd_registry  # noqa: E402
from codist.canonical import content_hash, prd_hash  # noqa: E402
from codist.ledger_store import Ledger  # noqa: E402

from tests import design_chain_support as support  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "audit" / "grant-channel"
GRANT = FIXTURE / "arch" / "grants" / "GRANT-001.json"
AT = support.FIXED_AT


def write_prd(root: Path) -> tuple[dict, str, str]:
    """PRD rev1：正文 + artifact + REGISTRY + ``prd.registered``，全部由 API 生成。"""
    block = support.prd_block()
    block["revision"] = 1
    support.write_prd_block(root, block)
    digest_hash = prd_hash(block)
    content_digest = content_hash({
        "requirements": block.get("requirements"),
        "acceptance": block.get("acceptance"),
    })
    prd_registry.write_artifact(root, block, digest_hash, content_digest)
    prd_registry.append_registry(root, {
        "prd_id": "PRD-0001",
        "revision": 1,
        "prd_hash": digest_hash,
        "digest": content_digest,
        "at": AT,
    })
    Ledger(root).append(
        "prd.registered",
        {"role": "validator", "id": "codist.prd"},
        {"kind": "prd", "id": "PRD-0001", "rev": 1},
        {
            "prd_id": "PRD-0001",
            "revision": 1,
            "prd_hash": digest_hash,
            "digest": content_digest,
            "title": "夹具 PRD",
            "req_count": len(block.get("requirements") or []),
            "ac_count": len(block.get("acceptance") or []),
            "confirmed_by": "operator",
            "confirmed_at": AT,
        },
        at=AT,
    )
    return block, digest_hash, content_digest


def main() -> int:
    # 1) 保留既有授权：字节读取 → 整目录重建 → 原样写回。
    grant_bytes = GRANT.read_bytes()
    shutil.rmtree(FIXTURE, ignore_errors=True)
    (FIXTURE / "arch" / "grants").mkdir(parents=True, exist_ok=True)
    GRANT.write_bytes(grant_bytes)

    # 2) PRD rev1 + 账本 prd.registered。
    _block, digest_hash, _content_digest = write_prd(FIXTURE)

    # 3) ARCH rev1（arch@3，带 prd pin 与 operator 签字）+ arch.registered 事件。
    installed = support.append_arch(
        FIXTURE,
        dict(
            support.arch_block(revision=1),
            prd={"id": "PRD-0001", "rev": 1, "hash": digest_hash},
        ),
    )

    # 4) 影响面记录：major，affected.milestones 含 M6（授权要放行的就是它）。
    support.write_impact(
        FIXTURE,
        level="major",
        prd_rev=1,
        arch_rev=1,
        affected={"components": [], "modules": [], "milestones": ["M6"], "drawings": []},
    )

    # 5) 运行时锁不是数据；夹具里不保留它。
    (FIXTURE / "ledger" / ".lock").unlink(missing_ok=True)

    manifest = {
        "fixture": FIXTURE.relative_to(ROOT).as_posix(),
        "prd": {"id": "PRD-0001", "revision": 1, "prd_hash": digest_hash},
        "arch": {"id": "ARCH-0001", "revision": 1, "arch_hash": installed["digest"]},
        "impact": {
            "pair": "PRD-0001.rev1__ARCH-0001.rev1",
            "level": "major",
            "affected_milestones": ["M6"],
        },
        "ledger_events": ["prd.registered", "arch.registered"],
        "grant": "arch/grants/GRANT-001.json",
    }
    print(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
