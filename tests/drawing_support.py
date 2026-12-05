"""图纸测试夹具：最小合法图纸、签名版与 Markdown 包装。

样例 PRD 来自 ``tests/support.py``（直接解析 ``docs/PRD.draft.md``），
scope 只取 REQ-01 / AC-01，保证追溯检查有真实 id 可对。
"""

from __future__ import annotations

import copy
import json
from collections.abc import Iterator, Mapping
from contextlib import ExitStack, contextmanager
from unittest import mock

from codist.canonical import prd_digest, prd_hash
from codist.drawing_schema import drawing_hash

from tests.support import sample_block

DEMO_TASK = "T01"
DEMO_AUTHORITY = "demo.domain#run"
#: ``@3`` 夹具的验收命令：与任务步骤同目标，才能满足 REQ-62 的“AC 被步骤执行”。
STRICT_AC_CMD = "{python} -m unittest tests.test_demo"
STRICT_ENTRY_CMD = "{python} -m codist.demo run"
STRICT_ENTRY2_CMD = "{python} -m codist.late run"


@contextmanager
def stub_checker_functions(modules: Mapping[str, str]) -> Iterator[None]:
    """桩替换已绑定模块的检查函数，保留真实的装配入口。"""
    with ExitStack() as stack:
        for module, attr in modules.items():
            stack.enter_context(mock.patch(f"codist.{module}.{attr}", return_value=None))
        yield


def minimal_task(
    task_id: str = "T01",
    *,
    kind: str = "build",
    depends_on: tuple[str, ...] = (),
    authority: tuple[str, ...] = (DEMO_AUTHORITY,),
    req_refs: tuple[str, ...] = ("REQ-01",),
    ac_refs: tuple[str, ...] = ("AC-01",),
    run_id: str = "C-01",
) -> dict:
    """一个形状完整的任务块；测试按需改字段。"""
    return {
        "task_id": task_id,
        "title": f"{task_id} 的任务",
        "kind": kind,
        "depends_on": list(depends_on),
        "prerequisite": ["prd_registered(PRD-0001,1)"],
        "steps": [
            {
                "n": 1,
                "action": "写测试并实现",
                "run": {
                    "id": run_id,
                    "cmd": "{python} -m unittest tests.test_demo",
                    "expect_exit": 0,
                },
            }
        ],
        "done_when": {"evidence": [run_id], "fail": ["命令退出 0 但没有断言"]},
        "deliverables": [
            {
                "id": "D-01",
                "kind": "api",
                "name": "demo.run",
                "shape": "run(args) -> int；非法参数返回 2",
            }
        ],
        "expected": [
            {
                "id": "X-01",
                "kind": "machine",
                "run": run_id,
                "assert": "demo run 正常退出 0；坏参数退出 2",
            }
        ],
        "must_not": ["不得改变事件封套"],
        "traces": {"prd": None, "req_refs": list(req_refs), "ac_refs": list(ac_refs)},
        "touches": [],
        "declarations": {"authority_of": list(authority)},
    }


def minimal_drawing(prd_block: dict | None = None, *, schema: str = "codist/drawing@1") -> dict:
    """能通过 list 校验的最小图纸：1 个 build 任务、1 个入口、1 条 wiring。"""
    prd_source = sample_block() if prd_block is None else prd_block
    prd = {
        "id": prd_source["prd_id"],
        "rev": prd_source["revision"],
        "hash": prd_hash(prd_source),
    }
    task = minimal_task()
    task["traces"]["prd"] = copy.deepcopy(prd)
    return {
        "schema": schema,
        "drawing_id": "DRW-0001",
        "revision": 1,
        "title": "最小图纸",
        "milestone": "M1",
        "prd": prd,
        "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
        "entry": "T01",
        "architecture": {
            "layers": [
                {"id": "domain", "may_depend_on": [], "must_not_depend_on": ["io", "cli"]},
                {"id": "io", "may_depend_on": ["domain"], "must_not_depend_on": ["cli"]},
                {"id": "cli", "may_depend_on": ["domain", "io"], "must_not_depend_on": []},
            ],
            "modules": [
                {
                    "id": "demo.domain",
                    "layer": "domain",
                    "path_prefix": "src/codist/demo",
                    "responsibility": "纯函数",
                    "change_reason": "语义变化",
                },
                {
                    "id": "demo.cli",
                    "layer": "cli",
                    "path_prefix": "src/codist/demo",
                    "responsibility": "入口",
                    "change_reason": "命令面变化",
                },
            ],
            "forbidden_edges": [
                {"from": "domain", "to": "cli", "reason": "纯函数层不碰入口"}
            ],
            "ceilings": {"file_lines": 400, "type_members": 15, "method_lines": 60},
            "entrypoints": [
                {
                    "id": "EP-01",
                    "kind": "cli",
                    "created_by": "T01",
                    "invoke": "{python} -m codist.demo run",
                    "auth": "none",
                    "limits": {"timeout_s": 30},
                    "e2e": {"cmd": "{python} -m codist.demo run", "expect_exit": 0},
                }
            ],
            "wiring": [
                {
                    "id": "W-01",
                    "from": "entrypoint:EP-01",
                    "to": DEMO_AUTHORITY,
                    "negative_case": "坏参数返回 2",
                    "e2e": {"cmd": "{python} -m codist.demo run", "expect_exit": 0},
                    "negative": {
                        "cmd": "{python} -m codist.demo run --bad",
                        "expect_exit": 2,
                        "error_code": "E_CMD_NOT_PORTABLE",
                    },
                }
            ],
        },
        "tasks": [task],
        "forbidden": [".git/**"],
    }


def signed_drawing(prd_block: dict | None = None, *, schema: str = "codist/drawing@1") -> dict:
    """最小图纸 + operator 确认；drawing_hash 按当前机器块重算。"""
    block = minimal_drawing(prd_block, schema=schema)
    block["confirmation"] = {
        "by": "operator",
        "at": "2026-10-20T00:00:00.000Z",
        "drawing_hash": drawing_hash(block),
    }
    return block


def _v7_reachable(architecture: dict) -> set[str]:
    """从每个入口按 wiring 做 BFS，返回可达节点与 ``module#symbol`` 的模块名。"""
    wiring = [edge for edge in architecture.get("wiring") or [] if isinstance(edge, dict)]
    adjacency: dict[str, list[str]] = {}
    for edge in wiring:
        source, target = edge.get("from"), edge.get("to")
        if isinstance(source, str) and isinstance(target, str):
            adjacency.setdefault(source, []).append(target)
    reached: set[str] = set()
    for entrypoint in architecture.get("entrypoints") or []:
        if not isinstance(entrypoint, dict) or not entrypoint.get("id"):
            continue
        queue = [entrypoint["id"], f"entrypoint:{entrypoint['id']}"]
        seen: set[str] = set()
        while queue:
            for target in adjacency.get(queue.pop(), []):
                if target not in seen:
                    seen.add(target)
                    queue.append(target)
        reached |= seen
    module_names = {node.split("#", 1)[0] for node in reached if "#" in node}
    return reached | module_names


def next_wiring_id(wiring: list[dict]) -> str:
    """下一个未占用的 ``W-xx`` 编号（夹具补 @7 可达边时用）。"""
    used = {edge.get("id") for edge in wiring if isinstance(edge, dict)}
    number = 1
    while f"W-{number:02d}" in used:
        number += 1
    return f"W-{number:02d}"


def upgrade_to_v7(block: dict, *, test_path: str = "tests/test_demo.py") -> dict:
    """把 ``@6`` 夹具升级成 ``@7`` 可注册形状（REQ-126 的夹具迁移）。

    只补 ``@7`` 强制、且与测试语义无关的东西：每步 ``do/intent/expect``、
    交付物 ``produces`` 或 ``infrastructure``、首个任务对夹具测试文件的
    ``created`` 覆盖，以及 ``@7`` 接线可达性（声明模块必须被入口走到）。
    已有值一律不覆盖，测试可以按需先写自己的值。
    """
    block["schema"] = "codist/drawing@7"
    tasks = [task for task in block.get("tasks") or [] if isinstance(task, dict)]
    for task in tasks:
        for step in task.get("steps") or []:
            if not isinstance(step, dict):
                continue
            step.setdefault("do", step.get("action") or "按图纸实现")
            step.setdefault("intent", "green")
            step.setdefault("expect", "run 退出 0")
        for deliverable in task.get("deliverables") or []:
            if not isinstance(deliverable, dict):
                continue
            if "produces" not in deliverable and "infrastructure" not in deliverable:
                deliverable["infrastructure"] = {
                    "owner": task.get("task_id"),
                    "reason": "夹具交付物由该任务装配",
                }
    if tasks:
        declarations = tasks[0].setdefault("declarations", {})
        created = declarations.setdefault("created", [])
        if not any(
            isinstance(item, dict) and item.get("path") == test_path for item in created
        ):
            created.append({"path": test_path, "reason": "夹具测试文件，由首个任务创建"})

    architecture = block.get("architecture")
    if isinstance(architecture, dict):
        wiring = [
            edge for edge in architecture.get("wiring") or [] if isinstance(edge, dict)
        ]
        modules = [
            item for item in architecture.get("modules") or [] if isinstance(item, dict)
        ]
        module_ids = {item.get("id") for item in modules}
        # 接线节点 ``module#symbol`` 的模块必须在本图声明，否则 @7 判不可解析。
        for edge in wiring:
            for side in ("from", "to"):
                node = edge.get(side)
                if not isinstance(node, str) or "#" not in node:
                    continue
                module_id = node.split("#", 1)[0]
                if not module_id or module_id in module_ids:
                    continue
                modules.append(
                    {
                        "id": module_id,
                        "layer": "domain",
                        "path_prefix": f"src/codist/{module_id.split('.')[-1]}",
                        "responsibility": "夹具模块",
                        "change_reason": "夹具",
                    }
                )
                module_ids.add(module_id)
        architecture["modules"] = modules
        architecture["wiring"] = wiring
        entrypoints = [
            item
            for item in architecture.get("entrypoints") or []
            if isinstance(item, dict) and item.get("id")
        ]
        if entrypoints:
            reached = _v7_reachable(architecture)
            first = tasks[0] if tasks else None
            declarations = first.setdefault("declarations", {}) if first else {}
            authorities = declarations.setdefault("authority_of", [])
            known_authorities: set[str] = set()
            for task in tasks:
                declared = task.get("declarations")
                if not isinstance(declared, dict):
                    continue
                known_authorities.update(
                    value
                    for value in declared.get("authority_of") or []
                    if isinstance(value, str)
                )
            for module in modules:
                module_id = module.get("id")
                if not module_id or module_id in reached:
                    continue
                authority = f"{module_id}#run"
                if authority not in known_authorities:
                    authorities.append(authority)
                    known_authorities.add(authority)
                entrypoint = entrypoints[0]
                invoke = entrypoint.get("invoke") or "{python} -m codist.demo run"
                wiring.append(
                    {
                        "id": next_wiring_id(wiring),
                        "from": f"entrypoint:{entrypoint['id']}",
                        "to": authority,
                        "negative_case": f"只打到 {authority} 的坏输入返回 2",
                        "e2e": {"cmd": invoke, "expect_exit": 0},
                        "negative": {
                            # 每条边的负例必须用能区分这条边的输入（M6）：同一个
                            # ``--bad`` 不能既证明 CLI 边又证明 domain 边。
                            "cmd": f"{invoke} --bad {module_id}",
                            "expect_exit": 2,
                            "error_code": "E_CMD_NOT_PORTABLE",
                        },
                    }
                )
    return block


def drawing_markdown(block: dict) -> str:
    body = json.dumps(block, ensure_ascii=False, indent=2)
    return f"# 最小图纸\n\n正文只解释，不是契约。\n\n```codist-drawing\n{body}\n```\n"


def strict_prd_block() -> dict:
    """样例 PRD 的 ``@3`` 版：把 AC-01 的验收命令改成步骤能直接执行的那个测试。

    ``@3`` 起 ``drawing check`` 要求“认领的 command 型 AC 必须被任务步骤执行”，
    样例 PRD 原文的 ``codist.ledger rotate --force`` 与配置任务无关；夹具里只替换
    这一条命令，其余字段保持原样。
    """
    block = sample_block()
    for acceptance in block["acceptance"]:
        if acceptance.get("ac_id") == "AC-01":
            acceptance["verify"] = {"kind": "command", "cmd": STRICT_AC_CMD, "expect_exit": 0}
    return block


def signed_strict_sample(at: str = "2026-10-20T00:00:00.000Z") -> dict:
    """``strict_prd_block`` + 操作员确认（摘要按替换后的模块重算）。"""
    block = strict_prd_block()
    block["confirmation"] = {
        "by": "operator",
        "at": at,
        "digest": prd_digest(block["requirements"], block["acceptance"]),
        "projection": {
            "requirements": copy.deepcopy(block["requirements"]),
            "acceptance": copy.deepcopy(block["acceptance"]),
        },
    }
    return block


def compliant_task(ac_id: str = "AC-03", req_id: str = "REQ-01") -> dict:
    """能过 ``@3`` 严判的任务：交付物回指 REQ，入口被步骤走到。"""
    task = minimal_task(ac_refs=(ac_id,), req_refs=(req_id,))
    task["steps"].append({
        "n": 2,
        "action": "跑入口",
        "run": {"id": "C-02", "cmd": STRICT_ENTRY_CMD, "expect_exit": 0},
    })
    task["done_when"]["evidence"] = ["C-01", "C-02"]
    task["deliverables"][0]["req_refs"] = [req_id]
    return task


def _traceable_ac(prd_block: dict) -> tuple[str, str]:
    """挑一条非 command 型 AC（manual / file）及其所属 REQ。

    严判要求 command 型 AC 被认领任务实际执行；最小夹具的步骤只跑一个测试，
    因此用 manual/file 型 AC 作追溯目标，避免为了夹具去伪造命令覆盖。
    """
    owner: dict[str, str] = {}
    for requirement in prd_block.get("requirements") or []:
        for ac_id in requirement.get("acceptance") or []:
            owner.setdefault(ac_id, requirement.get("req_id"))
    for acceptance in prd_block.get("acceptance") or []:
        ac_id = acceptance.get("ac_id")
        verify = acceptance.get("verify") if isinstance(acceptance.get("verify"), dict) else {}
        if ac_id in owner and verify.get("kind") != "command":
            return ac_id, owner[ac_id]
    raise ValueError("PRD 里没有可追溯的非 command 型 AC；夹具需要一条 manual/file AC")


def compliant_drawing(prd_block: dict | None = None) -> dict:
    """``@5`` 最小图纸：能过 REQ-62/REQ-69 的严判层（首次注册要求最新 schema）。"""
    source = sample_block() if prd_block is None else prd_block
    ac_id, req_id = _traceable_ac(source)
    block = minimal_drawing(source, schema="codist/drawing@5")
    task = compliant_task(ac_id, req_id)
    task["prerequisite"] = [f"prd_registered({block['prd']['id']},{block['prd']['rev']})"]
    task["traces"] = {"prd": copy.deepcopy(block["prd"]),
                      "req_refs": [req_id], "ac_refs": [ac_id]}
    block["tasks"] = [task]
    block["scope"] = {"req_refs": [req_id], "ac_refs": [ac_id]}
    return block


def signed_compliant(prd_block: dict | None = None) -> dict:
    block = compliant_drawing(prd_block)
    block["confirmation"] = {
        "by": "operator",
        "at": "2026-10-20T00:00:00.000Z",
        "drawing_hash": drawing_hash(block),
    }
    return block


def strict_drawing(prd_block: dict | None = None) -> dict:
    """``@5`` 夹具：AC-01 是 command 型，C-01 真跑它，C-02 走入口。"""
    source = strict_prd_block() if prd_block is None else prd_block
    block = minimal_drawing(source, schema="codist/drawing@5")
    task = compliant_task("AC-01", "REQ-01")
    task["prerequisite"] = [f"prd_registered({block['prd']['id']},{block['prd']['rev']})"]
    task["traces"] = {"prd": copy.deepcopy(block["prd"]),
                      "req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}
    block["tasks"] = [task]
    block["scope"] = {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}
    return block


def two_task_drawing(prd_block: dict | None = None) -> dict:
    """``strict_drawing`` + 一个依赖 T01 的 T02，用来构造后置任务/自证反例。"""
    block = strict_drawing(prd_block)
    second = copy.deepcopy(block["tasks"][0])
    second["task_id"] = "T02"
    second["title"] = "T02 的任务"
    second["depends_on"] = ["T01"]
    second["declarations"] = {"authority_of": ["demo.late#run"]}
    second["steps"].append({
        "n": 3,
        "action": "跑 T02 的入口",
        "run": {"id": "C-03", "cmd": STRICT_ENTRY2_CMD, "expect_exit": 0},
    })
    second["done_when"]["evidence"] = ["C-01", "C-02", "C-03"]
    block["tasks"].append(second)
    block["architecture"]["entrypoints"].append({
        "id": "EP-02",
        "kind": "cli",
        "created_by": "T02",
        "invoke": STRICT_ENTRY2_CMD,
        "auth": "none",
        "limits": {"timeout_s": 30},
        "e2e": {"cmd": STRICT_ENTRY2_CMD, "expect_exit": 0},
    })
    block["architecture"]["wiring"].append({
        "id": "W-02",
        "from": "entrypoint:EP-02",
        "to": "demo.late#run",
        "negative_case": "坏参数返回 2",
        "e2e": {"cmd": STRICT_ENTRY2_CMD, "expect_exit": 0},
        "negative": {
            "cmd": "{python} -m codist.late run --bad",
            "expect_exit": 2,
            "error_code": "E_CMD_NOT_PORTABLE",
        },
    })
    return block
