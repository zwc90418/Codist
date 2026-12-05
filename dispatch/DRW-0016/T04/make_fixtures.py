"""生成 T04 的两份图纸夹具（一次性的器具脚本，夹具本身已入库）。

夹具放在 ``tests/fixtures/audit/no-src/`` 与 ``tests/fixtures/audit/ghost-entry/``，
都是**自带 PRD 的独立根**：``--root`` 指到目录时，读的是夹具自己的 PRD，不去碰真实
仓库的 src/、账本与注册表。

- ``no-src``：没有源码树，AC 命令的模块既不在磁盘、也不在本图声明里
  → REQ-112 的 fail-closed 必须拒（E_AC_UNREACHABLE）。
- ``ghost-entry``：``DRW-0001`` 是“有任务覆盖但没在 modules 里声明”，
  ``DRW-0002`` 是“声明了但没有任何任务覆盖”（REQ-113 的两个反向）。

用法：``py -3 dispatch/DRW-0016/T04/make_fixtures.py``
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from codist.canonical import prd_hash  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures" / "audit"


def _prd(prd_id: str, title: str, cmd: str, source: str) -> dict:
    return {
        "schema": "codist/prd@2",
        "prd_id": prd_id,
        "revision": 1,
        "title": title,
        "goal": title,
        "requirements": [{
            "req_id": "REQ-01",
            "statement": "夹具需求：入口与 AC 的可解析性判定。",
            "origin": "user",
            "source_refs": [source],
            "acceptance": ["AC-01"],
        }],
        "acceptance": [{
            "ac_id": "AC-01",
            "criterion": "夹具验收：命令必须解析得到。",
            "verify": {"kind": "command", "cmd": cmd, "expect_exit": 0},
        }],
    }


def _write_markdown(path: Path, tag: str, block: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(block, ensure_ascii=False, indent=2)
    path.write_text(
        f"# 夹具\n\n正文只解释，不是契约。\n\n```{tag}\n{body}\n```\n",
        encoding="utf-8", newline="\n",
    )


def _task(pin: dict, cmd: str, authority: list[str], deliverable: str) -> dict:
    return {
        "task_id": "T01",
        "title": "夹具任务",
        "kind": "build",
        "depends_on": [],
        "prerequisite": [f"prd_registered({pin['id']},{pin['rev']})"],
        "steps": [{"n": 1, "action": "跑入口", "run": {
            "id": "C-01", "cmd": cmd, "expect_exit": 0}}],
        "done_when": {"evidence": ["C-01"], "fail": ["命令退出 0 但没有断言"]},
        "deliverables": [{
            "id": "D-01",
            "kind": "artifact",
            "name": deliverable,
            "shape": "夹具交付物",
            "req_refs": ["REQ-01"],
        }],
        "expected": [{"id": "X-01", "kind": "machine", "run": "C-01",
                      "assert": "命令的退出码与判据一致"}],
        "must_not": ["不得把未实现的路径当成已交付"],
        "traces": {"prd": dict(pin), "req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
        "touches": ["errors"],
        "declarations": {
            "authority_of": list(authority),
            "error_taxonomy": ["business_reject", "input"],
        },
    }


def _architecture(
    modules: list[dict], invoke: str, wiring_to: str, *, at6: bool
) -> dict:
    architecture = {
        "layers": [
            {"id": "domain", "may_depend_on": [], "must_not_depend_on": ["cli"]},
            {"id": "io", "may_depend_on": ["domain"], "must_not_depend_on": ["cli"]},
            {"id": "cli", "may_depend_on": ["domain", "io"], "must_not_depend_on": []},
        ],
        "modules": modules,
        "forbidden_edges": [
            {"from": "domain", "to": "cli", "reason": "纯判定层不碰入口"}],
        "ceilings": {"file_lines": 400, "type_members": 15, "method_lines": 60},
        "entrypoints": [{
            "id": "EP-01",
            "kind": "cli",
            "created_by": "T01",
            "invoke": invoke,
            "auth": "none",
            "limits": {"timeout_s": 30},
            "e2e": {"cmd": invoke, "expect_exit": 0},
        }],
        "wiring": [{
            "id": "W-01",
            "from": "entrypoint:EP-01",
            "to": wiring_to,
            "negative_case": "坏参数返回 2",
            "e2e": {"cmd": invoke, "expect_exit": 0},
            "negative": {"cmd": invoke + " --bad", "expect_exit": 2},
        }],
    }
    if at6:
        architecture["arch"] = {
            "arch_id": "ARCH-9002", "revision": 1, "hash": "0" * 64}
    return architecture


def _drawing(
    drawing_id: str,
    title: str,
    pin: dict,
    invoke: str,
    modules: list[dict],
    wiring_to: str,
    authority: list[str],
    *,
    at6: bool,
    deliverable: str,
) -> dict:
    return {
        "schema": "codist/drawing@6" if at6 else "codist/drawing@1",
        "drawing_id": drawing_id,
        "revision": 1,
        "title": title,
        "milestone": "M1",
        "prd": dict(pin),
        "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
        "entry": "T01",
        "architecture": _architecture(modules, invoke, wiring_to, at6=at6),
        "tasks": [_task(pin, invoke, authority, deliverable)],
        "forbidden": [".git/**"],
    }


def _module(module_id: str, prefix: str, layer: str = "io") -> dict:
    return {
        "id": module_id,
        "layer": layer,
        "path_prefix": prefix,
        "responsibility": "夹具模块",
        "change_reason": "夹具变化",
    }


def _write_plan(directory: Path) -> None:
    path = directory / "docs" / "plan.milestones.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({
            "schema": "codist/plan-milestones@1",
            "milestones": [{"id": "M1", "after": []}],
            "requirement_milestone": {"REQ-01": "M1"},
        }, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )


def build_no_src() -> None:
    directory = FIXTURES / "no-src"
    _write_plan(directory)
    prd = _prd(
        "PRD-9001",
        "冷启动夹具：没有源码树、也没有足以判定的模块声明",
        "{python} -m codist.no_src_fixture_missing --check",
        "codist/2026-11-08-audit-gaps#06",
    )
    pin = {"id": prd["prd_id"], "rev": prd["revision"], "hash": prd_hash(prd)}
    _write_markdown(directory / "prd" / "PRD-9001.md", "codist-prd", prd)
    drawing = _drawing(
        "DRW-0001",
        "冷启动夹具：AC 命令解析不到、本图也没声明它",
        pin,
        "{python} -m codist.no_src_fixture_missing --check",
        [_module("fixture_other", "src/codist/fixture_other.py")],
        "fixture_other#run",
        ["fixture_other#run"],
        at6=False,
        deliverable="src/codist/fixture_other.py",
    )
    _write_markdown(directory / "DRW-0001.md", "codist-drawing", drawing)


def build_ghost_entry() -> None:
    directory = FIXTURES / "ghost-entry"
    _write_plan(directory)
    prd = _prd(
        "PRD-9002",
        "入口生产者夹具：有覆盖没声明 / 声明了没覆盖",
        "{python} -m codist.ghost_entry run",
        "codist/2026-11-08-audit-gaps#07",
    )
    pin = {"id": prd["prd_id"], "rev": prd["revision"], "hash": prd_hash(prd)}
    _write_markdown(directory / "prd" / "PRD-9002.md", "codist-prd", prd)
    # c2：有任务覆盖（authority ghost_entry#run）但 modules 里没有 ghost_entry。
    _write_markdown(
        directory / "DRW-0001.md",
        "codist-drawing",
        _drawing(
            "DRW-0001",
            "入口生产者反例：有任务覆盖但没在 modules 里声明",
            pin,
            "{python} -m codist.ghost_entry run",
            [_module("fixture_module", "src/codist/fixture_module.py")],
            "ghost_entry#run",
            ["ghost_entry#run"],
            at6=True,
            deliverable="src/codist/fixture_module.py",
        ),
    )
    # c3：modules 声明了 ghost_entry，但没有任何任务覆盖它。
    _write_markdown(
        directory / "DRW-0002.md",
        "codist-drawing",
        _drawing(
            "DRW-0002",
            "入口生产者反例：声明了但没有任务覆盖",
            pin,
            "{python} -m codist.ghost_entry run",
            [_module("ghost_entry", "src/codist/ghost_entry.py", layer="cli")],
            "ghost_entry#run",
            ["other_module#run"],
            at6=True,
            deliverable="src/codist/ghost_entry.py",
        ),
    )


def main() -> int:
    build_no_src()
    build_ghost_entry()
    print("fixtures written")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
