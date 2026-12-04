"""DRW-0012 变更与依赖的测试夹具构造器（REQ-34/35/36/38/40）。

一个最小但**真能过 full 注册**的项目根：

- ``prd/PRD-9001.md`` + ``prd/REGISTRY.json`` + ``prd/PRD-9001.rev1.json``；
- ``docs/plan.milestones.json``（M9，无前置）；
- ``arch/ARCH-9001.md`` + ``arch.registered``（``tests.arch_support`` 的同一份测试 ARCH）；
- ``ledger/``：``prd.registered``、``arch.registered``、``drawing.validated``...；
- ``drawings/``：``DRW-xxxx.rev<n>.json`` + ``REGISTRY.json``。

rev1 由 ``drawing.check_file`` 真注册；rev2 候选块由 ``repair_candidate`` /
``scope_candidate`` 派生。所有产物都写在调用方给的临时根里（离线、可重复），
静态夹具（``tests/fixtures/amend-cycle`` 等）用 ``dispatch/M3/B4/build-fixtures.py``
按同一套函数生成。
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from codist import drawing
from codist.canonical import prd_digest, prd_hash
from codist.declarations import drawing_hash
from codist.ledger_store import Ledger

from tests import arch_support
from tests.drawing_support import compliant_drawing, next_wiring_id, upgrade_to_v7
from tests.support import write_review_record
from tests.registration_support import fixture_append

PRD_ID = "PRD-9001"
MILESTONE = "M9"
DRAWING_ID = "DRW-9002"


def tiny_prd() -> dict:
    """两需求两验收的最小 PRD；AC-02 是 manual，避开“命令型 AC 必须被步骤执行”。"""
    requirements = [
        {
            "req_id": "REQ-01",
            "statement": "夹具需求一：变更与依赖的基础行为。",
            "origin": "user",
            "source_refs": ["fixture/codist#01"],
            "acceptance": ["AC-01"],
        },
        {
            "req_id": "REQ-02",
            "statement": "夹具需求二：scope 增删与跨图依赖的对照面。",
            "origin": "user",
            "source_refs": ["fixture/codist#02"],
            "acceptance": ["AC-02"],
        },
    ]
    acceptance = [
        {
            "ac_id": "AC-01",
            "criterion": "夹具验收一：文件存在。",
            "verify": {"kind": "file", "path": "docs/notes.md", "contains": "fixture"},
        },
        {
            "ac_id": "AC-02",
            "criterion": "夹具验收二：人工观察。",
            "verify": {"kind": "manual", "steps": ["看一眼"]},
        },
    ]
    block = {
        "schema": "codist/prd@2",
        "prd_id": PRD_ID,
        "revision": 1,
        "title": "DRW-0012 变更与依赖夹具 PRD",
        "goal": "给 amend / scope / 跨图 / skip-resume 的夹具提供可注册的追溯对象。",
        "requirements": requirements,
        "acceptance": acceptance,
        "constraints": [],
        "out_of_scope": [],
        "open_questions": [],
        "undecided": [],
        "sources": [],
    }
    block["confirmation"] = {
        "by": "operator",
        "at": "2026-11-05T00:00:00.000Z",
        "digest": prd_digest(requirements, acceptance),
        "projection": {
            "requirements": copy.deepcopy(requirements),
            "acceptance": copy.deepcopy(acceptance),
        },
    }
    return block


def prd_markdown(block: dict) -> str:
    body = json.dumps(block, ensure_ascii=False, indent=2)
    return f"# {block['prd_id']}\n\n```codist-prd\n{body}\n```\n"


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def write_block(root: Path, block: dict, name: str | None = None) -> Path:
    path = root / "drawings" / (name or f"{block['drawing_id']}.md")
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(block, ensure_ascii=False, indent=2)
    path.write_text(f"# {block['drawing_id']} 候选\n\n```codist-drawing\n{body}\n```\n",
                    encoding="utf-8", newline="\n")
    return path


def _dry_run_at(block: dict) -> str:
    from codist.drawing_relations import _moment

    confirmation = block.get("confirmation")
    raw = confirmation.get("at") if isinstance(confirmation, dict) else None
    if isinstance(raw, str) and _moment(raw) is not None:
        return raw
    return "2026-11-05T00:00:00.000Z"


def write_dry_run(root: Path, block: dict) -> Path:
    """首稿/新稿的干跑记录必须含本稿完整 64 位 drawing_hash 行与带时区 at 行。"""
    path = root / "dispatch" / block["drawing_id"] / "dry-run.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    text = (
        f"# {block['drawing_id']} rev{block['revision']} 干跑记录\n\n"
        f"drawing_hash: {drawing_hash(block)}\n"
        f"at: {_dry_run_at(block)}\n\n"
        "- 依据：夹具 PRD-9001 rev1；测试 ARCH-9001 rev1；`codist/drawing@7`\n\n"
        "## 缺口\n\n"
        "1. 夹具缺口：临时根没有 src/ 源码树。\n\n"
        "## 处置\n\n"
        "| 缺口 | 处置 |\n|---|---|\n"
        "| 1 | 夹具根只服务变更与依赖测试，不主张源码存在。 |\n"
    )
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def write_candidate(root: Path, block: dict) -> Path:
    """写一份候选稿并补上这一稿的干跑记录（amend / check 的入口都走它）。"""
    write_dry_run(root, block)
    return write_block(root, block)


def seed_project(root: Path, *, prd: dict | None = None) -> dict:
    """写 PRD / 里程碑 / ARCH / prd.registered；返回 PRD 机器块。"""
    prd = tiny_prd() if prd is None else prd
    (root / "prd").mkdir(parents=True, exist_ok=True)
    (root / "prd" / f"{PRD_ID}.md").write_text(prd_markdown(prd), encoding="utf-8", newline="\n")
    content_hash = prd_hash(prd)
    digest = prd_digest(prd["requirements"], prd["acceptance"])
    write_json(
        root / "prd" / "REGISTRY.json",
        {
            "schema": "codist/prd-registry@1",
            "entries": [
                {
                    "prd_id": PRD_ID,
                    "revision": prd["revision"],
                    "prd_hash": content_hash,
                    "digest": prd_digest(prd["requirements"], prd["acceptance"]),
                }
            ],
        },
    )
    write_json(
        root / "prd" / f"{PRD_ID}.rev{prd['revision']}.json",
        {
            "schema": "codist/prd-artifact@1",
            "prd_id": PRD_ID,
            "revision": prd["revision"],
            "prd_hash": content_hash,
            "digest": digest,
            "machine": prd,
        },
    )
    write_json(
        root / "docs" / "plan.milestones.json",
        {"milestones": [{"id": MILESTONE, "after": []}]},
    )
    (root / "docs" / "notes.md").parent.mkdir(parents=True, exist_ok=True)
    (root / "docs" / "notes.md").write_text("fixture\n", encoding="utf-8", newline="\n")
    arch_support.install(root)
    fixture_append(Ledger(root),
        "prd.registered",
        {"role": "validator", "id": "codist.prd"},
        {"kind": "prd", "id": PRD_ID, "rev": prd["revision"]},
        {
            "prd_id": PRD_ID,
            "revision": prd["revision"],
            "prd_hash": content_hash,
            "digest": digest,
            "title": prd["title"],
            "req_count": len(prd["requirements"]),
            "ac_count": len(prd["acceptance"]),
            "confirmed_by": prd["confirmation"]["by"],
            "confirmed_at": prd["confirmation"]["at"],
        },
    )
    # REQ-78/79/80/81：首个钉这版 PRD 的图要有独立评审记录。
    write_review_record(root, prd)
    return prd


def base_block(prd: dict, *, drawing_id: str = DRAWING_ID, revision: int = 1) -> dict:
    """能过 ``@7`` full 注册的最小图纸块（compliant_drawing + ARCH pin + 签名）。"""
    block = compliant_drawing(prd)
    block["drawing_id"] = drawing_id
    block["revision"] = revision
    block["milestone"] = MILESTONE
    block["title"] = f"{drawing_id} 变更与依赖夹具"
    for task in block["tasks"]:
        task["prerequisite"] = [
            f"prd_registered({PRD_ID},{prd['revision']})",
            f"milestone_confirmed({MILESTONE})",
        ]
    arch_support.pin(block)
    upgrade_to_v7(block)
    block.pop("confirmation", None)
    block["confirmation"] = {
        "by": "operator",
        "at": "2026-11-05T00:00:00.000Z",
        "drawing_hash": drawing_hash(block),
    }
    return block


def _resign(block: dict) -> dict:
    block.pop("confirmation", None)
    block["confirmation"] = {
        "by": "operator",
        "at": "2026-11-05T00:00:00.000Z",
        "drawing_hash": drawing_hash(block),
    }
    return block


def resign(block: dict) -> dict:
    """改过机器块之后重新签名（测试里等价于“督导改完再确认”）。"""
    return _resign(block)


def register(root: Path, block: dict) -> dict:
    """真注册一个 revision；有 finding 直接炸掉，避免夹具悄悄带病。"""
    path = write_candidate(root, block)
    findings = drawing.check_file(path, root=root)
    assert findings == [], [f"{item['code']} {item['path']} {item['message']}" for item in findings]
    return block


def build_root(root: Path, *, drawing_id: str = DRAWING_ID) -> dict:
    """造一个已注册 rev1 的最小项目根，返回 rev1 机器块。"""
    prd = seed_project(root)
    block = base_block(prd, drawing_id=drawing_id, revision=1)
    register(root, block)
    return block


def _extra_task(block: dict, task_id: str, *, kind: str, depends_on: list[str],
                authority: str, invoke: str, req_refs: list[str] | None = None) -> dict:
    """按 T01 的形状派生一个新任务（步骤、证据、交付物、断言都齐全）。"""
    template = copy.deepcopy(block["tasks"][0])
    template["task_id"] = task_id
    template["title"] = f"{task_id} 的任务"
    template["kind"] = kind
    template["depends_on"] = list(depends_on)
    template["declarations"] = {"authority_of": [authority]}
    template["deliverables"][0]["name"] = authority
    template["deliverables"][0]["req_refs"] = list(
        req_refs
        if req_refs is not None
        else (block["tasks"][0]["deliverables"][0].get("req_refs") or [])
    )
    # 新任务的第二步真跑它自己创建的入口，否则 E_WIRING_UNWALKED 会拦下这份夹具。
    template["steps"] = [
        {
            "n": 1,
            "action": "写测试并实现",
            "run": {"id": "C-01", "cmd": "{python} -m unittest tests.test_demo", "expect_exit": 0},
        },
        {
            "n": 2,
            "action": f"跑 {task_id} 的入口",
            "run": {"id": "C-02", "cmd": invoke, "expect_exit": 0},
        },
    ]
    template["expected"] = [{
        "id": "X-01",
        "kind": "machine",
        "run": "C-02",
        "assert": "入口正常退出 0；坏参数退出 2",
    }]
    template["done_when"] = {"evidence": ["C-01", "C-02"], "fail": ["命令退出 0 但没有断言"]}
    return template


def _add_entry(block: dict, *, entry_id: str, task_id: str, authority: str,
               invoke: str) -> None:
    architecture = block["architecture"]
    architecture["entrypoints"].append({
        "id": entry_id,
        "kind": "cli",
        "created_by": task_id,
        "invoke": invoke,
        "auth": "none",
        "limits": {"timeout_s": 30},
        "e2e": {"cmd": invoke, "expect_exit": 0},
    })
    architecture["wiring"].append({
        "id": next_wiring_id(architecture["wiring"]),
        "from": f"entrypoint:{entry_id}",
        "to": authority,
        "negative_case": "坏参数返回 2",
        "e2e": {"cmd": invoke, "expect_exit": 0},
        "negative": {
            "cmd": invoke + " --bad",
            "expect_exit": 2,
            "error_code": "E_CMD_NOT_PORTABLE",
        },
    })


def repair_candidate(rev1: dict, *, task_id: str = "T02", revision: int = 2) -> dict:
    """rev1 → rev2：只新增一个 ``kind=repair`` 任务（AC-50 正例）。"""
    block = copy.deepcopy(rev1)
    block["revision"] = revision
    invoke = "{python} -m codist.demo repair"
    task = _extra_task(block, task_id, kind="repair", depends_on=["T01"],
                       authority="demo.late#run", invoke=invoke)
    block["tasks"].append(task)
    _add_entry(block, entry_id="EP-02", task_id=task_id, authority="demo.late#run",
               invoke=invoke)
    upgrade_to_v7(block)
    return _resign(block)


def scope_candidate(rev1: dict, *, revision: int = 2) -> dict:
    """rev1 → rev2：scope 加 REQ-02/AC-02 并挂一个 build 任务（AC-52 正例）。"""
    block = copy.deepcopy(rev1)
    block["revision"] = revision
    invoke = "{python} -m codist.demo scope"
    task = _extra_task(block, "T02", kind="build", depends_on=["T01"],
                       authority="demo.late#run", invoke=invoke, req_refs=["REQ-02"])
    task["traces"] = {
        "prd": copy.deepcopy(block["prd"]),
        "req_refs": ["REQ-02"],
        "ac_refs": ["AC-02"],
    }
    block["tasks"].append(task)
    block["scope"] = {
        "req_refs": sorted(set(block["scope"]["req_refs"]) | {"REQ-02"}),
        "ac_refs": sorted(set(block["scope"]["ac_refs"]) | {"AC-02"}),
    }
    _add_entry(block, entry_id="EP-02", task_id="T02", authority="demo.late#run",
               invoke=invoke)
    upgrade_to_v7(block)
    return _resign(block)


def scope_reduction_candidate(
    rev1: dict, *, revision: int = 2, drop_task: str = "T02"
) -> dict:
    """rev1（含 T02: REQ-02/AC-02）→ rev2：移出 REQ-02/AC-02，写全四段去向。"""
    block = copy.deepcopy(rev1)
    block["revision"] = revision
    block["tasks"] = [task for task in block["tasks"] if task.get("task_id") != drop_task]
    architecture = block["architecture"]
    architecture["entrypoints"] = [
        item for item in architecture["entrypoints"]
        if item.get("created_by") != drop_task
    ]
    architecture["wiring"] = [
        item for item in architecture["wiring"]
        if item.get("to") != "demo.late#run"
    ]
    # T02 是 demo.late 的唯一属主：任务与边都撤掉后，模块声明也必须撤掉，
    # 否则 @7 的可达性判据会报“声明模块没有任何节点可达”。
    architecture["modules"] = [
        item for item in architecture["modules"] if item.get("id") != "demo.late"
    ]
    block["scope"] = {
        "req_refs": [ref for ref in block["scope"]["req_refs"] if ref != "REQ-02"],
        "ac_refs": [ref for ref in block["scope"]["ac_refs"] if ref != "AC-02"],
    }
    block["scope_change"] = {
        "removed_refs": [
            {
                "ref": "REQ-02",
                "to": "DRW-9003",
                "approved_by": "operator",
                "at": "2026-11-05T01:00:00.000Z",
            },
            {
                "ref": "AC-02",
                "to": "DRW-9003",
                "approved_by": "operator",
                "at": "2026-11-05T01:00:00.000Z",
            },
        ]
    }
    return _resign(block)


def two_task_rev1(root: Path, *, drawing_id: str = "DRW-9004") -> dict:
    """rev1 就带 T02（REQ-02/AC-02）的根：给 scope 缩减夹具用。"""
    prd = seed_project(root)
    block = base_block(prd, drawing_id=drawing_id, revision=1)
    invoke = "{python} -m codist.demo scope"
    task = _extra_task(block, "T02", kind="build", depends_on=["T01"],
                       authority="demo.late#run", invoke=invoke, req_refs=["REQ-02"])
    task["traces"] = {
        "prd": copy.deepcopy(block["prd"]),
        "req_refs": ["REQ-02"],
        "ac_refs": ["AC-02"],
    }
    block["tasks"].append(task)
    block["scope"] = {"req_refs": ["REQ-01", "REQ-02"], "ac_refs": ["AC-01", "AC-02"]}
    _add_entry(block, entry_id="EP-02", task_id="T02", authority="demo.late#run",
               invoke=invoke)
    upgrade_to_v7(block)
    _resign(block)
    register(root, block)
    return block


def foreign_block(
    prd: dict,
    drawing_id: str,
    *,
    module: str = "alpha",
    command: str = "{python} -m codist.alpha run",
    revision: int = 1,
    depends_on: list[str] | None = None,
) -> dict:
    """第二张图的夹具：换模块与入口命令，避免 E_OWNER_DUPLICATE / E_ENTRY_RELABELED。"""
    block = base_block(prd, drawing_id=drawing_id, revision=revision)
    block["title"] = f"{drawing_id} 同里程碑第二张图"
    architecture = block["architecture"]
    architecture["modules"] = [{
        "id": module,
        "layer": "domain",
        "path_prefix": f"src/codist/{module}",
        "responsibility": "夹具模块",
        "change_reason": "夹具",
    }]
    authority = f"{module}#run"
    task = block["tasks"][0]
    task["declarations"] = {"authority_of": [authority]}
    task["deliverables"][0]["name"] = authority
    if depends_on is not None:
        task["depends_on"] = list(depends_on)
    task["steps"] = [
        {"n": 1, "action": "写测试并实现",
         "run": {"id": "C-01", "cmd": "{python} -m unittest tests.test_demo", "expect_exit": 0}},
        {"n": 2, "action": f"跑 {drawing_id} 的入口",
         "run": {"id": "C-02", "cmd": command, "expect_exit": 0}},
    ]
    task["done_when"] = {"evidence": ["C-01", "C-02"], "fail": ["命令退出 0 但没有断言"]}
    entrypoint = architecture["entrypoints"][0]
    entrypoint["invoke"] = command
    entrypoint["e2e"] = {"cmd": command, "expect_exit": 0}
    wiring = architecture["wiring"][0]
    wiring["to"] = authority
    wiring["e2e"] = {"cmd": command, "expect_exit": 0}
    wiring["negative"] = {
        "cmd": command + " --bad",
        "expect_exit": 2,
        "error_code": "E_CMD_NOT_PORTABLE",
    }
    # 换模块后只保留这一条边：base_block 为 demo.cli 补的可达边在这里已无意义。
    architecture["wiring"] = [wiring]
    upgrade_to_v7(block)
    return _resign(block)


def mark_accepted(root: Path, drawing_id: str, task_id: str) -> None:
    """账本里把任务标记为已受理（REQ-34 的冻结事实）。"""
    Ledger(root).append(
        "task.accepted",
        {"role": "supervisor", "id": "codist.supervisor"},
        {"kind": "task", "id": task_id},
        {"task_id": task_id, "drawing_id": drawing_id},
    )


def mark_skipped(
    root: Path,
    drawing_id: str,
    task_id: str,
    *,
    kind: str = "deferred",
    superseded_by: str | None = None,
) -> None:
    payload: dict[str, Any] = {
        "task_id": task_id,
        "drawing_id": drawing_id,
        "kind": kind,
        "capability_ref": "operator@2026-11-05#skip",
        "reason": "夹具：跳过该任务",
    }
    if superseded_by is not None:
        payload["superseded_by"] = superseded_by
    Ledger(root).append(
        "task.skipped",
        {"role": "supervisor", "id": "codist.supervisor"},
        {"kind": "task", "id": task_id},
        payload,
    )


def mark_resumed(root: Path, drawing_id: str, task_id: str) -> None:
    Ledger(root).append(
        "task.resumed",
        {"role": "supervisor", "id": "codist.supervisor"},
        {"kind": "task", "id": task_id},
        {
            "task_id": task_id,
            "drawing_id": drawing_id,
            "capability_ref": "operator@2026-11-05#resume",
            "reason": "夹具：恢复该任务",
        },
    )


def append_raw(
    root: Path,
    event_type: str,
    payload: dict,
    *,
    drawing_id: str,
    task_id: str,
    at: str = "2026-11-05T02:00:00.000Z",
) -> dict:
    """写一条**链合法但 payload 可能不合规**的事件；给“账本读面拒绝坏状态”的夹具用。

    正常入口 ``Ledger.append`` 会先跑 ``validate_payload``；这里绕过它，只用
    ``envelope_hash`` 把封套补齐，让读者在 ``verified_events`` 里才撞上坏 payload
    （``E_SEGMENT_TAMPERED`` / 退出 2）。
    """
    from codist.canonical import canonical_bytes
    from codist.ledger_core import ZERO_HASH, envelope_hash

    ledger = Ledger(root)
    previous = ledger.last()
    event = {
        "v": 1,
        "seq": previous["seq"] + 1 if previous else 1,
        "event_id": f"fixture-{event_type}-{payload.get('task_id', 'x')}",
        "type": event_type,
        "at": at,
        "actor": {"role": "supervisor", "id": "codist.supervisor"},
        "object": {"kind": "task", "id": task_id},
        "cause_seq": None,
        "payload": payload,
        "prev_hash": previous["hash"] if previous else ZERO_HASH,
    }
    event["hash"] = envelope_hash(event)
    ledger.path.parent.mkdir(parents=True, exist_ok=True)
    with ledger.path.open("ab") as handle:
        handle.write(canonical_bytes(event) + b"\n")
    return event
