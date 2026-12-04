"""M4.2 设计链夹具：可注册的 ``@3`` ARCH、成对影响面记录、占位与账本事件。

所有夹具都只写**临时根**：``tests`` 里没有一条用例会碰到真实仓库的 ``ledger/``、
``arch/`` 或 ``reviews/``。时间一律用注入常量 :data:`FIXED_AT`，不读系统时钟。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from codist import arch_impact, arch_schema, impact_cone, impact_cone_inputs, review_placeholder
from codist.arch_schema import content_digest
from codist.arch_snapshot import write_snapshot
from codist.canonical import content_hash, prd_hash
from codist.ledger_store import Ledger
from tests.support import ROOT
from tests.registration_support import fixture_append

FIXED_AT = "2026-11-05T00:00:00+08:00"
PROMPT = review_placeholder.PROMPT_TEMPLATE
FIXTURE_SOURCE_MODULES = (
    "declarations", "checklist", "decision", "drawing_relations", "prd_revision", "ownership",
    "drawing_checks", "portability", "clock",
)


def clock_modules(component: str) -> list[dict[str, str]]:
    return [dict(id=name, component=component, layer="domain", status="existing")
            for name in FIXTURE_SOURCE_MODULES]


def write_clock_sources(root: Path) -> None:
    sources = root / "src/codist"
    sources.mkdir(parents=True, exist_ok=True)
    for name in FIXTURE_SOURCE_MODULES:
        path = sources / f"{name}.py"
        if not path.exists():
            if name == "clock":
                path.write_bytes((ROOT / "src/codist/clock.py").read_bytes())
            else:
                path.write_text("pass\n", encoding="utf-8")


def arch_block(**overrides: Any) -> dict[str, Any]:
    """一份可检查的 @4 ARCH；需要历史块的用例显式选版本。"""
    block: dict[str, Any] = {
        "schema": arch_schema.SCHEMA,
        "arch_id": "ARCH-0001",
        "revision": 1,
        "title": "夹具架构",
        "mode": "standard",
        "prd": {"id": "PRD-0001", "rev": 19, "hash": PRD_HASH},
        "components": [
            {"id": "core", "req_refs": ["REQ-01"], "rejects": ["含 I/O 的核心规则"]},
            {"id": "review", "req_refs": ["REQ-02"], "rejects": ["无评审记录的提交"]},
        ],
        "layers": [
            {"id": "domain", "role": "domain", "definition": "领域规则", "depends_on": [],
             "rejects": ["含 I/O 的模块"]},
            {"id": "service", "role": "service", "definition": "编排", "depends_on": ["domain"],
             "rejects": ["领域规则"]},
            {"id": "io", "role": "io", "definition": "外部读写", "depends_on": ["domain"],
             "rejects": ["领域规则"]},
            {"id": "cli", "role": "delivery", "definition": "交付入口",
             "depends_on": ["service"], "rejects": ["领域规则"]},
            {"id": "adapter", "role": "io", "definition": "适配器", "depends_on": ["io"],
             "rejects": ["领域规则"]},
            {"id": "agent", "role": "delivery", "definition": "agent 交互",
             "depends_on": ["cli"], "rejects": ["领域规则"]},
        ],
        "modules": [
            {"id": "core_rule", "component": "core", "layer": "domain", "status": "planned"},
            {"id": "review_placeholder", "component": "review", "layer": "service", "status": "planned"},
        ] + clock_modules("core"),
        "technology": [
            {"point": point, "na": True, "reason": "夹具不涉及"} for point in arch_schema.TECH_POINT_IDS
        ],
        "build_buy": [
            {"need": "夹具", "options": ["自造"], "chosen": "自造", "license": "n/a",
             "maintenance": "n/a", "exit_cost": "n/a", "rejected_reason": "没有可复用项"}
        ],
        "confirmation": {"by": "operator", "at": FIXED_AT},
        "drivers": [{"id": "D1", "priority": 1, "scenario": "读取夹具", "budget": "10ms", "calibrated": True}],
        "conflict_rule": "正确性优先",
        "adrs": [],
        "current_state": [{"claim": "PRD 已登记", "evidence": [
            {"path": "prd/REGISTRY.json", "line": 1, "kind": "artifact"},
        ]}],
        "target_state": [{"id": "T1", "statement": "核心与评审", "modules": ["core_rule", "review_placeholder"],
                          "req_refs": ["REQ-01", "REQ-02"]}],
        "gaps": [{"id": "G1", "from": "手工", "to": "机器检查", "owner": "supervisor", "retire_at": "M3"}],
        "migrations": [{"id": "T1", "step": 1, "owner": "supervisor", "retire_at": "M3"}],
    }
    block.update(overrides)
    return block


def arch_markdown(block: dict[str, Any]) -> str:
    return ("# " + str(block.get("arch_id")) + "\n\n```codist-arch\n"
            + json.dumps(block, ensure_ascii=False, indent=2) + "\n```\n")


def append_arch(
    root: str | Path,
    block: dict[str, Any],
    *,
    path: Path | None = None,
    write_body: bool = True,
    snapshot: bool = True,
) -> dict[str, Any]:
    """写正文（可选快照）+ ``arch.registered`` 事件，返回 ``{digest, body_path, event}``。

    ``path`` 用于"候选文件还没提升为 ``arch/<id>.md``"的场景：事件 + 快照先落，
    正文稍后由调用方决定要不要写。
    """
    root = Path(root)
    text = arch_markdown(block)
    body_path = root / "arch" / f"{block['arch_id']}.md"
    if write_body:
        body_path.parent.mkdir(parents=True, exist_ok=True)
        body_path.write_text(text, encoding="utf-8", newline="\n")
    digest = content_digest(block)
    payload: dict[str, Any] = {
        "schema": "codist/arch@3",
        "arch_id": block["arch_id"],
        "revision": block["revision"],
        "arch_hash": digest,
        "prd": block.get("prd"),
        "confirmation": block.get("confirmation"),
    }
    if snapshot:
        payload["snapshot"] = write_snapshot(root, block["arch_id"], block["revision"], text)
    event = fixture_append(Ledger(root),
        "arch.registered",
        {"role": "validator", "id": "codist.arch"},
        {"kind": "arch", "id": block["arch_id"], "rev": block["revision"]},
        payload,
    )
    return {"digest": digest, "body_path": body_path, "event": event}


def append_legacy_arch(root: str | Path, block: dict[str, Any]) -> dict[str, Any]:
    """``@2`` 时代的 ``arch.registered``：没有 schema / snapshot / confirmation。"""
    payload = {
        "arch_id": block["arch_id"],
        "revision": block["revision"],
        "arch_hash": content_digest(block),
        "prd": block.get("prd"),
    }
    event = fixture_append(Ledger(root),
        "arch.registered",
        {"role": "validator", "id": "codist.arch"},
        {"kind": "arch", "id": block["arch_id"], "rev": block["revision"]},
        payload,
    )
    return {"digest": payload["arch_hash"], "event": event}


def append_prd(root: str | Path, revision: int = 19, digest: str = "a" * 64) -> dict[str, Any]:
    return fixture_append(Ledger(root),
        "prd.registered",
        {"role": "validator", "id": "codist.prd"},
        {"kind": "prd", "id": "PRD-0001", "rev": revision},
        {
            "prd_id": "PRD-0001",
            "revision": revision,
            "prd_hash": digest,
            "digest": content_hash({"requirements": [], "acceptance": []}),
            "title": "夹具 PRD",
            "req_count": 0,
            "ac_count": 0,
            "confirmed_by": "operator",
            "confirmed_at": FIXED_AT,
        },
    )


def empty_diff(from_rev: int = 0, to_rev: int = 1, **overrides: Any) -> dict[str, Any]:
    diff: dict[str, Any] = {
        "base": {"arch_id": "ARCH-0001", "revision": from_rev, "hash": "0" * 64},
        "head": {"arch_id": "ARCH-0001", "revision": to_rev, "hash": "1" * 64},
        "components": {"added": [], "removed": []},
        "modules": {"added": [], "removed": [], "relayered": []},
        "drawings": {"affected": []},
        "flags": [],
    }
    diff.update(overrides)
    return diff


def write_impact(
    root: str | Path,
    *,
    level: str = "none",
    prd_rev: int = 19,
    arch_rev: int = 1,
    affected: dict[str, Any] | None = None,
    diff: dict[str, Any] | None = None,
    revision: int = 1,
    bootstrap: bool = False,
    revert_of: int | None = None,
    decided_by: str = "operator",
    capability_ref: str | None = None,
    evidence_diff_sha: str | None = None,
) -> dict[str, Any]:
    """写一条影响面记录；默认 ``none`` + 能算就按内容算出的真实 diff。"""
    if diff is None:
        previous = arch_impact._previous_revision(root, "ARCH-0001", arch_rev)
        computed, available = (None, False) if previous is None else arch_impact.compute_diff(
            root, arch_id="ARCH-0001", from_rev=previous, to_rev=arch_rev)
        diff = computed if available else empty_diff(arch_rev - 1, arch_rev)
    record = arch_impact.make_record(
        value=arch_impact.pair("PRD-0001", prd_rev, "ARCH-0001", arch_rev),
        level=level,
        affected=affected or {},
        diff=diff if diff is not None else empty_diff(arch_rev - 1, arch_rev),
        summary="夹具判定",
        rationale="夹具理由",
        decided_by=decided_by,
        at=FIXED_AT,
        capability_ref=capability_ref,
        revision=revision,
        bootstrap=bootstrap,
        revert_of=revert_of,
    )
    if evidence_diff_sha is not None:
        record["evidence"]["diff_sha256"] = evidence_diff_sha
    ledger = events(root)
    if impact_cone.pair_requires_v2(root, ledger, record["pair"]):
        base_pair = impact_cone_inputs.authoritative_base_pair(ledger, record["pair"])
        assert base_pair is not None
        bundle = impact_cone_inputs.load_cone_inputs(
            root, base_pair=base_pair, head_pair=record["pair"], events=ledger,
        )
        cone = impact_cone.compute(bundle)
        evidence = Path(root) / "arch" / "ARCH-0001.md"
        record.update(schema=impact_cone.SCHEMA_V2, cone=cone, three_defenses={
            "contract_break": [
                {"kind": kind, "target": target, "verdict": "no_break",
                 "rationale": "夹具已核", "evidence": evidence.relative_to(root).as_posix()}
                for kind, target in impact_cone.second_order_targets(cone)
            ],
            "scope_drift": "夹具范围不变", "silent_degrade": "夹具输入钉死",
        })
        for key in ("components", "modules", "drawings"):
            record["affected"][key] = sorted(set(record["affected"][key]) | set(cone["first_order"][key]))
        impact_cone.write_record(root, record)
    else:
        arch_impact.write_record(root, record)
    return record


def write_grant(
    root: str | Path,
    *,
    grant_id: str = "G-0001",
    task: str = "DRW-0014/T01",
    drawings: list[str] | None = None,
    milestones: list[str] | None = None,
    expires_at: str = "2026-12-31T23:59:59+08:00",
    **overrides: Any,
) -> Path:
    document = {
        "schema": arch_impact.GRANT_SCHEMA,
        "grant_id": grant_id,
        "task": task,
        "scope": {"drawings": drawings or [], "milestones": milestones or []},
        "owner": "operator",
        "capability_ref": "operator@2026-11-05:authorize-M4.2#independent-task",
        "at": FIXED_AT,
        "expires_at": expires_at,
        "reason": "夹具：operator 授权的独立任务",
    }
    document.update(overrides)
    directory = Path(root) / arch_impact.GRANT_DIR
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{document['grant_id']}.json"
    path.write_text(
        json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )
    return path


def write_placeholder(
    root: str | Path, *, kind: str, artifact_id: str, revision: int, digest: str,
    **overrides: Any,
) -> Path:
    data = review_placeholder.make_placeholder(
        kind, artifact_id, revision, digest,
        reason=overrides.pop("reason", "夹具：尚未评审"),
        target_milestone=overrides.pop("target_milestone", "M4"),
        created_by=overrides.pop("created_by", "supervisor"),
        at=overrides.pop("at", FIXED_AT),
    )
    data.update(overrides)
    return review_placeholder.write_placeholder(root, data)


def write_debt(root: str | Path, items: list[dict[str, Any]]) -> Path:
    directory = Path(root) / arch_impact.DEBT_PATH
    directory.parent.mkdir(parents=True, exist_ok=True)
    directory.write_text(json.dumps({
        "schema": arch_impact.DEBT_SCHEMA,
        "items": items,
    }, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return directory


def prd_block(requirements: tuple[str, ...] = ("REQ-01", "REQ-02")) -> dict[str, Any]:
    """一份最小可解析的 PRD 机器块（``milestones`` 用它算 prd_hash 与 REQ 集合）。"""
    return {
        "schema": "codist/prd@2",
        "prd_id": "PRD-0001",
        "revision": 19,
        "title": "夹具 PRD",
        "requirements": [
            {"req_id": req, "statement": f"{req} 的陈述", "origin": "user",
             "acceptance": [f"AC-{index + 1:02d}"], "source_refs": [f"fixture/prd#{index + 1:02d}"]}
            for index, req in enumerate(requirements)
        ],
        "acceptance": [
            {"ac_id": f"AC-{index + 1:02d}", "criterion": "夹具验收",
             "verify": {"kind": "command", "cmd": "x", "expect_exit": 0}}
            for index, _req in enumerate(requirements)
        ],
    }


PRD_HASH = prd_hash(prd_block())


def write_prd_doc(
    root: str | Path, requirements: tuple[str, ...] = ("REQ-01", "REQ-02")
) -> dict[str, Any]:
    """把 PRD 机器块写进 ``prd/PRD-0001.md``，返回块本身（``prd_hash`` 由调用方算）。"""
    block = prd_block(requirements)
    path = Path(root) / "prd" / "PRD-0001.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# 夹具 PRD\n\n```codist-prd\n"
                    + json.dumps(block, ensure_ascii=False, indent=2) + "\n```\n",
                    encoding="utf-8", newline="\n")
    return block


def milestones_block(arch_ref: dict[str, Any] | None, prd: dict[str, Any],
                     *, groups: list[list[str]] | None = None,
                     **overrides: Any) -> dict[str, Any]:
    """``codist-milestones@2`` 草案：默认两个里程碑，``arch`` / ``scale_hint`` 可覆盖。"""
    groups = groups or [["REQ-01"], ["REQ-02"]]
    block: dict[str, Any] = {
        "schema": "codist/milestones@2",
        "prd": {"id": "PRD-0001", "rev": 19, "hash": prd["hash"]},
        "arch": arch_ref or {"id": "ARCH-0001", "rev": 1, "hash": "0" * 64},
        "scale_hint": {
            "mode": "target_count",
            "target": len(groups),
            "derived_count": len(groups),
            "rationale": "夹具按目标个数推导里程碑个数",
        },
        "milestones": [
            {
                "id": f"M{index + 1}",
                "title": f"里程碑 {index + 1}",
                "after": [] if index == 0 else [f"M{index}"],
                "from_state": "起点",
                "to_state": "终点",
                "req_refs": list(group),
            }
            for index, group in enumerate(groups)
        ],
    }
    block.update(overrides)
    return block


def milestones_markdown(block: dict[str, Any]) -> str:
    return ("# 划分\n\n```codist-milestones\n"
            + json.dumps(block, ensure_ascii=False, indent=2) + "\n```\n")


def write_prd_revert_fixture(
    root: str | Path, *, revision: int = 20, revert_to: int = 18, same_content: bool = True
) -> dict[str, Any]:
    """写「PRD 回滚」夹具：当前正文 ``prd/PRD-0001.md``（rev N）+ 被回滚版本的产物。

    ``same_content=True`` 时两份的**语义内容**相同（只差 revision），
    ``impact@1.revert_of`` 才核得过去。
    """
    current = prd_block()
    current["revision"] = revision
    path = Path(root) / "prd" / "PRD-0001.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# 夹具 PRD\n\n```codist-prd\n"
                    + json.dumps(current, ensure_ascii=False, indent=2) + "\n```\n",
                    encoding="utf-8", newline="\n")
    older = prd_block() if same_content else prd_block(("REQ-09", "REQ-10"))
    older["revision"] = revert_to
    artifact = Path(root) / "prd" / f"PRD-0001.rev{revert_to}.json"
    artifact.write_text(json.dumps({
        "schema": "codist/prd-artifact@1",
        "prd_id": "PRD-0001",
        "revision": revert_to,
        "prd_hash": content_hash(older),
        "digest": content_hash(older),
        "machine": older,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return current


def write_prd_history(
    root: str | Path,
    *,
    revisions: tuple[int, ...] = (19, 20),
    different_at: int | None = None,
    requirements: tuple[str, ...] = ("REQ-01", "REQ-02"),
) -> dict[str, Any]:
    """注册若干 PRD revision（正文取最后一版），并写它们的 ``prd/<id>.rev<n>.json`` 产物。

    ``different_at`` 指定的那一版用另一套 REQ，用来构造"内容其实没回滚"的反例。
    ``prd.registered`` 的 ``prd_hash`` 一律是真算出来的哈希（与注册门同一口径）。
    """
    from codist.prd_parse import parse_document as parse_prd

    latest = max(revisions)
    current: dict[str, Any] | None = None
    existing = {
        event["payload"]["revision"]: event["payload"].get("prd_hash")
        for event in Ledger(root).events()
        if event.get("type") == "prd.registered"
        and isinstance(event.get("payload"), dict)
        and event["payload"].get("prd_id") == "PRD-0001"
    }
    for revision in revisions:
        if different_at is not None and revision == different_at:
            block = prd_block(("REQ-09", "REQ-10"))
        else:
            block = prd_block(requirements)
        block["revision"] = revision
        text = ("# 夹具 PRD\n\n```codist-prd\n"
                + json.dumps(block, ensure_ascii=False, indent=2) + "\n```\n")
        parsed, findings = parse_prd(text)
        assert parsed is not None and not findings, findings
        digest = prd_hash(parsed)
        artifact = Path(root) / "prd" / f"PRD-0001.rev{revision}.json"
        artifact.parent.mkdir(parents=True, exist_ok=True)
        artifact.write_text(json.dumps({
            "schema": "codist/prd-artifact@1",
            "prd_id": "PRD-0001",
            "revision": revision,
            "prd_hash": digest,
            "digest": content_hash({"requirements": parsed.get("requirements"),
                                    "acceptance": parsed.get("acceptance")}),
            "machine": parsed,
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        if revision == latest:
            (Path(root) / "prd" / "PRD-0001.md").write_text(text, encoding="utf-8", newline="\n")
            current = parsed
        if revision in existing:
            assert existing[revision] == digest, (
                f"{root} 里 PRD rev{revision} 已注册为 {existing[revision]}，与夹具的 {digest} 冲突"
            )
            continue
        fixture_append(Ledger(root),
            "prd.registered",
            {"role": "validator", "id": "codist.prd"},
            {"kind": "prd", "id": "PRD-0001", "rev": revision},
            {
                "prd_id": "PRD-0001",
                "revision": revision,
                "prd_hash": digest,
                "digest": content_hash({"requirements": parsed.get("requirements"),
                                        "acceptance": parsed.get("acceptance")}),
                "title": "夹具 PRD",
                "req_count": len(parsed.get("requirements") or []),
                "ac_count": len(parsed.get("acceptance") or []),
                "confirmed_by": "operator",
                "confirmed_at": FIXED_AT,
            },
        )
    assert current is not None
    return current


def write_prd_registry(
    root: str | Path, *, revision: int = 19, prd_hash: str = PRD_HASH
) -> Path:
    """写 ``prd/REGISTRY.json`` 与钉住版本的 PRD 正文（RV-03/04 的夹具前提）。"""
    path = Path(root) / "prd" / "REGISTRY.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "schema": "codist/prd-registry@1",
        "entries": [{"prd_id": "PRD-0001", "revision": revision, "prd_hash": prd_hash}],
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    write_prd_doc(root)
    return path


def write_prd_block(root: str | Path, block: dict[str, Any]) -> Path:
    """把**给定**的 PRD 机器块写进 ``prd/PRD-0001.md``（REQ-114 的夹具用它改 revision）。"""
    path = Path(root) / "prd" / "PRD-0001.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# 夹具 PRD\n\n```codist-prd\n"
                    + json.dumps(block, ensure_ascii=False, indent=2) + "\n```\n",
                    encoding="utf-8", newline="\n")
    return path


def milestones_confirm_root(
    root: str | Path,
    *,
    arch_rev: int = 1,
    level: str = "none",
    groups: list[list[str]] | None = None,
) -> dict[str, Any]:
    """一套「可确认的 plan」夹具根：注册 PRD rev19 + ARCH、写影响面、写 plan 草案。

    三方 pin 默认**一致**（计划 = PRD 账本 = ARCH 注册事件）；反例由调用方改其中一侧，
    这样「三方核对」的每条反例都只动一个事实。返回的 ``plan`` 就是草案块本身。
    """
    base = Path(root)
    prd = prd_block()
    path = write_prd_block(base, prd)
    digest = prd_hash(prd)
    installed = append_arch(
        base, dict(arch_block(revision=arch_rev),
                   prd={"id": "PRD-0001", "rev": 19, "hash": digest})
    )
    append_prd(base, 19, digest=digest)
    write_impact(base, level=level, arch_rev=arch_rev)
    plan = milestones_block(
        {"id": "ARCH-0001", "rev": arch_rev, "hash": installed["digest"]},
        {"hash": digest},
        groups=groups,
    )
    write_plan_draft(base, plan)
    return {"root": base, "prd": prd, "prd_path": path, "digest": digest,
            "arch": installed, "plan": plan}


def write_plan_draft(root: str | Path, block: dict[str, Any]) -> Path:
    """把里程碑草案写进 ``docs/MILESTONES.draft.md``（``milestones check/confirm`` 的输入）。"""
    path = Path(root) / "docs" / "MILESTONES.draft.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(milestones_markdown(block), encoding="utf-8", newline="\n")
    return path


def write_plan_placeholder(root: str | Path, block: dict[str, Any]) -> Path:
    """给这份草案写一份占位（``milestones confirm`` 的评审门要求二者之一）。"""
    from codist import milestones

    return write_placeholder(
        root, kind="milestones", artifact_id="MILESTONES", revision=1,
        digest=content_hash(milestones.plan_document(block)),
    )


def events(root: str | Path) -> list[dict[str, Any]]:
    return Ledger(root).verified_events()


def codes(findings: list[dict[str, str]]) -> list[str]:
    return sorted({item["code"] for item in findings})


__all__ = [
    "FIXED_AT",
    "append_arch",
    "append_legacy_arch",
    "append_prd",
    "arch_block",
    "arch_markdown",
    "codes",
    "empty_diff",
    "events",
    "milestones_block",
    "milestones_confirm_root",
    "milestones_markdown",
    "prd_block",
    "write_debt",
    "write_grant",
    "write_impact",
    "write_placeholder",
    "write_plan_draft",
    "write_plan_placeholder",
    "write_prd_block",
    "write_prd_doc",
    "write_prd_history",
    "write_prd_registry",
    "write_prd_revert_fixture",
]
