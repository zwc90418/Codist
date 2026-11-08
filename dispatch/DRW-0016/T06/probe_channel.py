"""DRW-0016/T06 收据探针：通道④ 在 ``milestone_confirm`` / ``milestone_close`` 的判定对照。

只写 ``tempfile`` 临时根，复制 ``tests/fixtures/audit/grant-*`` 里的授权文件；不碰真实
``arch/grants``、``ledger/``、``docs/``、``prd/``。时钟一律注入 ``NOW``，不读墙钟。

运行（仓库根）：

    $env:PYTHONPATH='src;.'; py -3 dispatch/DRW-0016/T06/probe_channel.py
"""

from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

from codist import arch_impact, milestones
from codist.canonical import content_hash, prd_hash

from tests import design_chain_support as support

NOW = "2026-11-08T21:00:00+08:00"
ROOT = Path(__file__).resolve().parents[3]
FIXTURES = ROOT / "tests" / "fixtures" / "audit"


def build_root() -> tuple[tempfile.TemporaryDirectory, Path, dict]:
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    prd = support.write_prd_doc(root)
    digest = prd_hash(prd)
    arch = dict(support.arch_block(revision=4),
                prd={"id": "PRD-0001", "rev": 19, "hash": digest})
    installed = support.append_arch(root, arch)
    support.append_prd(root, 19, digest=digest)
    support.write_impact(
        root, level="major", prd_rev=19, arch_rev=4,
        affected={"components": [], "modules": [],
                  "milestones": ["M6"], "drawings": []},
    )
    plan = support.milestones_block(
        {"id": "ARCH-0001", "rev": 4, "hash": installed["digest"]},
        {"hash": digest}, groups=[["REQ-01", "REQ-02"]],
    )
    plan["milestones"][0]["id"] = "M6"
    (root / "docs").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "MILESTONES.draft.md").write_text(
        support.milestones_markdown(plan), encoding="utf-8", newline="\n")
    support.write_placeholder(
        root, kind="milestones", artifact_id="MILESTONES", revision=1,
        digest=content_hash(milestones.plan_document(plan)),
    )
    return tmp, root, plan


def install_grant(root: Path, fixture: str) -> None:
    source = FIXTURES / fixture / "arch" / "grants" / "GRANT-001.json"
    target = root / "arch" / "grants" / "GRANT-001.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)


def verdict(root: Path, point: str, **kwargs) -> dict:
    return arch_impact.point_verdict(
        root, point, events=support.events(root), prd_id="PRD-0001", prd_rev=19,
        arch_id="ARCH-0001", arch_rev=4, now=NOW, **kwargs,
    )


def show(label: str, value: dict) -> None:
    print(f"    {label}: hold={[item['code'] for item in value['hold']]}")
    for item in value["hold"]:
        print(f"    {label}: message={item['message']}")
    print(f"    {label}: gate={json.dumps(value['gate'], ensure_ascii=False, sort_keys=True)}")


def main() -> int:
    tmp, root, _plan = build_root()
    try:
        document = arch_impact.status(root, now=NOW)
        states = {item["id"]: item["available"] for item in document["channels"]}
        print(f"[1] 无授权：通道表 {json.dumps(states, ensure_ascii=False, sort_keys=True)}")
        print(f"    授权表 {[item['grant_id'] for item in document['grants']]}")
        show("milestone_confirm(M6)", verdict(root, "milestone_confirm", milestones=["M6"]))

        install_grant(root, "grant-channel")
        document = arch_impact.status(root, now=NOW)
        states = {item["id"]: item["available"] for item in document["channels"]}
        print(f"[2] 有效授权：通道表 {json.dumps(states, ensure_ascii=False, sort_keys=True)}")
        print(f"    授权表 {[{'grant_id': g['grant_id'], 'expires_at': g['expires_at']} for g in document['grants']]}")
        show("milestone_confirm(M6)", verdict(root, "milestone_confirm", milestones=["M6"]))
        show("milestone_close(M6)", verdict(root, "milestone_close", milestone="M6"))
        show("milestone_close(M9)", verdict(root, "milestone_close", milestone="M9"))
        show("milestone_confirm(M9)", verdict(root, "milestone_confirm", milestones=["M9"]))
    finally:
        tmp.cleanup()

    for fixture in ("grant-expired", "grant-bad-shape"):
        tmp, root, _ = build_root()
        try:
            install_grant(root, fixture)
            print(f"[3] {fixture}：")
            show("milestone_confirm(M6)", verdict(root, "milestone_confirm", milestones=["M6"]))
        finally:
            tmp.cleanup()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
