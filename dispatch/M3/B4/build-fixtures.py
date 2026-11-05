"""一次性生成 DRW-0012 的静态夹具（tests/fixtures/{amend-cycle,scope-change,multi-drawing,
skip-resume,task-freeze}）。

只用 ``tests.change_support`` 的同一套构造器，所以静态夹具与单测夹具同源、可复跑：

    $env:PYTHONPATH='F:\\codist\\src'
    py dispatch/M3/B4/build-fixtures.py

生成之后可以重复运行 ``py -m codist.drawing amend ...``；rev1 已在夹具账本里注册，
``amend`` 对同一份候选是幂等的。
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests import change_support as support  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures"


def fresh(name: str) -> Path:
    path = FIXTURES / name
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True)
    return path


def write_candidate_block(root: Path, block: dict, name: str) -> Path:
    """写一份“坏”候选块：路径固定，让 wiring 的 negative 命令有落点。"""
    import json

    path = root / name
    body = json.dumps(block, ensure_ascii=False, indent=2)
    path.write_text(f"# {block['drawing_id']} 反例候选\n\n```codist-drawing\n{body}\n```\n",
                    encoding="utf-8", newline="\n")
    return path


def amend_cycle() -> None:
    """EP-01 / W-01..W-09：repair 正例 + 七个反例根。"""
    root = fresh("amend-cycle")
    rev1 = support.build_root(root, drawing_id="DRW-9002")
    support.write_candidate(root, support.repair_candidate(rev1))

    bad = fresh("amend-cycle/bad-scope")
    rev1 = support.build_root(bad, drawing_id="DRW-9002")
    support.write_candidate(bad, support.scope_candidate(rev1))

    bad = fresh("amend-cycle/bad-accepted")
    rev1 = support.build_root(bad, drawing_id="DRW-9002")
    support.mark_accepted(bad, "DRW-9002", "T01")
    candidate = support.repair_candidate(rev1)
    candidate["tasks"] = [task for task in candidate["tasks"] if task["task_id"] != "T01"]
    candidate["entry"] = "T02"
    support.write_candidate(bad, support.resign(candidate))

    bad = fresh("amend-cycle/bad-missing-refs")
    rev1 = support.two_task_rev1(bad, drawing_id="DRW-9002")
    candidate = support.scope_reduction_candidate(rev1)
    candidate.pop("scope_change", None)
    support.write_candidate(bad, support.resign(candidate))

    bad = fresh("amend-cycle/bad-dependency")
    rev1 = support.build_root(bad, drawing_id="DRW-9002")
    candidate = support.repair_candidate(rev1)
    candidate["tasks"][1]["depends_on"] = ["T01", "DRW-9005/T1"]
    support.write_candidate(bad, support.resign(candidate))

    bad = fresh("amend-cycle/bad-unknown-drawing")
    rev1 = support.build_root(bad, drawing_id="DRW-9002")
    candidate = support.repair_candidate(rev1)
    candidate["tasks"][1]["depends_on"] = ["T01", "DRW-9999/T01"]
    support.write_candidate(bad, support.resign(candidate))

    bad = fresh("amend-cycle/bad-superseded")
    rev1 = support.build_root(bad, drawing_id="DRW-9002")
    support.mark_skipped(bad, "DRW-9002", "T01", kind="superseded", superseded_by="T09")
    support.write_candidate(bad, support.repair_candidate(rev1))

    bad = fresh("amend-cycle/bad-out-of-scope")
    rev1 = support.build_root(bad, drawing_id="DRW-9002")
    candidate = support.repair_candidate(rev1)
    candidate["tasks"][1]["traces"]["ac_refs"] = ["AC-02"]
    support.write_candidate(bad, support.resign(candidate))


def scope_change() -> None:
    """EP-05 / W-11..W-12：scope 缩减正例 + 缺记录反例。"""
    root = fresh("scope-change")
    rev1 = support.two_task_rev1(root, drawing_id="DRW-9004")
    support.write_candidate(root, support.scope_reduction_candidate(rev1))

    bad = fresh("scope-change/bad-missing")
    rev1 = support.two_task_rev1(bad, drawing_id="DRW-9004")
    candidate = support.scope_reduction_candidate(rev1)
    candidate.pop("scope_change", None)
    support.write_candidate(bad, support.resign(candidate))

    bad = fresh("scope-change/bad-no-record")
    rev1 = support.two_task_rev1(bad, drawing_id="DRW-9004")
    candidate = support.scope_reduction_candidate(rev1)
    candidate["scope_change"] = {"removed_refs": []}
    support.write_candidate(bad, support.resign(candidate))


def multi_drawing() -> None:
    """W-13 / W-14 / AC-53：两张同里程碑图 + 未知图 / skipped 依赖反例。"""
    root = fresh("multi-drawing")
    prd = support.seed_project(root)
    support.register(root, support.base_block(prd, drawing_id="DRW-9005", revision=1))
    support.register(root, support.foreign_block(prd, "DRW-9006"))

    bad = fresh("multi-drawing/bad-unknown")
    prd = support.seed_project(bad)
    first = support.base_block(prd, drawing_id="DRW-9005", revision=1)
    support.register(bad, first)
    candidate = support.repair_candidate(first)
    candidate["tasks"][1]["depends_on"] = ["T01", "DRW-9999/T01"]
    support.write_candidate(bad, support.resign(candidate))

    bad = fresh("multi-drawing/bad-skipped")
    prd = support.seed_project(bad)
    first = support.base_block(prd, drawing_id="DRW-9005", revision=1)
    support.register(bad, first)
    support.register(bad, support.foreign_block(prd, "DRW-9006"))
    support.mark_skipped(bad, "DRW-9006", "T01", kind="deferred")
    candidate = support.repair_candidate(first)
    candidate["tasks"][1]["depends_on"] = ["T01", "DRW-9006/T01"]
    support.write_candidate(bad, support.resign(candidate))


def skip_resume() -> None:
    """W-15 / W-20 / AC-56：skip/resume 事件序列与两个坏根。"""
    root = fresh("skip-resume")
    block = support.two_task_rev1(root, drawing_id="DRW-9007")
    support.write_block(root, block)
    support.mark_skipped(root, "DRW-9007", "T02", kind="superseded", superseded_by="T01")
    support.mark_skipped(root, "DRW-9007", "T01", kind="deferred")
    support.mark_resumed(root, "DRW-9007", "T01")

    bad = fresh("skip-resume/bad-fold")
    block = support.two_task_rev1(bad, drawing_id="DRW-9007")
    support.write_block(bad, block)
    support.mark_skipped(bad, "DRW-9007", "T02", kind="superseded", superseded_by="T01")
    support.mark_resumed(bad, "DRW-9007", "T02")

    bad = fresh("skip-resume/bad-state")
    block = support.two_task_rev1(bad, drawing_id="DRW-9007")
    support.write_block(bad, block)
    support.append_raw(
        bad,
        "task.skipped",
        {"task_id": "T02", "drawing_id": "DRW-9007", "kind": "deferred"},
        drawing_id="DRW-9007",
        task_id="T02",
    )


def task_freeze() -> None:
    """T01 D-07：已受理任务夹具（rev1/rev2 + 四种坏候选 + 未派发可动对照）。"""
    root = fresh("task-freeze")
    rev1 = support.build_root(root, drawing_id="DRW-9010")
    support.mark_accepted(root, "DRW-9010", "T01")
    candidate = support.repair_candidate(rev1)
    candidate["tasks"][0]["title"] = "只改描述，不改 id/traces/断言/证据"
    support.write_candidate(root, support.resign(candidate))

    cases = root / "candidates"
    cases.mkdir()
    drop = support.repair_candidate(rev1)
    drop["tasks"] = [task for task in drop["tasks"] if task["task_id"] != "T01"]
    drop["entry"] = "T02"
    write_candidate_block(cases, support.resign(drop), "drop.md")

    rename = support.repair_candidate(rev1)
    rename["tasks"][0]["task_id"] = "T09"
    rename["entry"] = "T09"
    write_candidate_block(cases, support.resign(rename), "rename.md")

    traces = support.repair_candidate(rev1)
    traces["tasks"][0]["traces"]["ac_refs"] = ["AC-02"]
    write_candidate_block(cases, support.resign(traces), "traces.md")

    expected = support.repair_candidate(rev1)
    expected["tasks"][0]["expected"][0]["assert"] = "换一条断言"
    write_candidate_block(cases, support.resign(expected), "expected.md")

    evidence = support.repair_candidate(rev1)
    evidence["tasks"][0]["done_when"]["evidence"] = ["C-99"]
    write_candidate_block(cases, support.resign(evidence), "evidence.md")


def main() -> int:
    amend_cycle()
    scope_change()
    multi_drawing()
    skip_resume()
    task_freeze()
    print("fixtures written")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
