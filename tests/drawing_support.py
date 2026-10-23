"""图纸测试夹具：最小合法图纸、签名版与 Markdown 包装。

样例 PRD 来自 ``tests/support.py``（直接解析 ``docs/PRD.draft.md``），
scope 只取 REQ-01 / AC-01，保证追溯检查有真实 id 可对。
"""

from __future__ import annotations

import copy
import json

from codist.canonical import prd_hash
from codist.drawing_schema import drawing_hash

from tests.support import sample_block

DEMO_TASK = "T01"
DEMO_AUTHORITY = "demo.domain#run"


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
                    "negative": {"cmd": "{python} -m codist.demo run --bad", "expect_exit": 2},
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


def drawing_markdown(block: dict) -> str:
    body = json.dumps(block, ensure_ascii=False, indent=2)
    return f"# 最小图纸\n\n正文只解释，不是契约。\n\n```codist-drawing\n{body}\n```\n"
