"""Build DRW-0018 rev4 (@7).

Reads the rev3 machine block, applies the F1/F2/F3 repairs plus the @7 migration
fields, recomputes confirmation.drawing_hash and rewrites drawings/DRW-0018.md.

Kept inside dispatch/A1-DRW-0018/ so the repo scope rule is respected.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from codist.drawing_parse import parse_document
from codist.drawing_schema import drawing_hash

ROOT = Path(__file__).resolve().parents[3]
DRAWING = ROOT / "drawings" / "DRW-0018.md"

PRD = {
    "id": "PRD-0001",
    "rev": 33,
    "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5",
}
ARCH = {
    "arch_id": "ARCH-0001",
    "revision": 19,
    "hash": "9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d",
}

TZ = timezone(timedelta(hours=8))


def step(n, do, expect, run_id, cmd, intent="green", expect_exit=0):
    return {
        "n": n,
        "do": do,
        "intent": intent,
        "expect": expect,
        "run": {"id": run_id, "cmd": cmd, "expect_exit": expect_exit},
    }


def infra(owner):
    return {
        "owner": owner,
        "reason": "本图只登记归宿，产物消费由 ARCH 与实现承担",
    }


def main() -> None:
    text = DRAWING.read_text(encoding="utf-8")
    block, errors = parse_document(text)
    assert block is not None and not errors, errors

    block["schema"] = "codist/drawing@7"
    block["revision"] = 4
    block["prd"] = dict(PRD)
    block["architecture"]["arch"] = dict(ARCH)

    for task in block["tasks"]:
        task["traces"]["prd"] = dict(PRD)

    tasks = {task["task_id"]: task for task in block["tasks"]}

    # ---------------------------------------------------------------- T01
    t01 = tasks["T01"]
    t01["steps"] = [
        step(
            1,
            "执行 TechSubset c1：tech 未声明时不判，散文词不产生 finding，已注册 @6 不回溯",
            "tests.test_m5c_rules.TechSubset.test_c1 退出 0；AC-149/c1 由断言直接给出",
            "C-01",
            "{python} -m unittest tests.test_m5c_rules.TechSubset.test_c1",
        ),
        step(
            2,
            "执行 TechSubset c2：声明未登记库被拒，tech 不是字符串数组时结构层报 E_TYPE_MISMATCH",
            "tests.test_m5c_rules.TechSubset.test_c2 退出 0；AC-149/c2；E_TECH_SUBSET /tasks/0/tech/0",
            "C-02",
            "{python} -m unittest tests.test_m5c_rules.TechSubset.test_c2",
        ),
        step(
            3,
            "执行 TechSubset c3：ARCH decision/build_buy 已登记的库放行",
            "tests.test_m5c_rules.TechSubset.test_c3 退出 0；AC-149/c3 由断言直接给出",
            "C-03",
            "{python} -m unittest tests.test_m5c_rules.TechSubset.test_c3",
        ),
        step(
            4,
            "执行 TechSubset c4：同一能力双实现被拒，已登记为已选时放行",
            "tests.test_m5c_rules.TechSubset.test_c4 退出 0；AC-149/c4；E_TECH_SUBSET 由断言直接给出",
            "C-04",
            "{python} -m unittest tests.test_m5c_rules.TechSubset.test_c4",
        ),
        step(
            5,
            "跑本图 rev4 的 --stage list 自检：只作兼容性证据，不声称证明注册门或 wiring 接通",
            "`pass` 退出 0；本图块在 list 阶段可读（兼容性证据）；注册门由 EP-02/C-17 证明",
            "C-05",
            "{python} -m codist.drawing check drawings/DRW-0018.md --stage list",
        ),
        step(
            6,
            "一次跑完 TechSubset 整个测试类：c1…c4 加 test_entry_wiring 的真实入口汇总",
            "tests.test_m5c_rules.TechSubset 退出 0：c1…c4 全绿且 test_entry_wiring 真跑 drawing.validate_machine",
            "C-10",
            "{python} -m unittest tests.test_m5c_rules.TechSubset",
        ),
    ]
    t01["done_when"]["evidence"] = ["C-01", "C-02", "C-03", "C-04", "C-05", "C-10"]
    for deliverable in t01["deliverables"]:
        owner = {
            "D-01": "drawing_checks",
            "D-02": "T01",
            "D-08": "drawing_schema",
            "D-09": "T01",
        }[deliverable["id"]]
        deliverable["infrastructure"] = infra(owner)
    t01["expected"] = [
        {
            "id": "X-01",
            "kind": "machine",
            "run": "C-10",
            "assert": (
                "TechSubset 类 c1…c4 一次跑完全绿（同一命令直接覆盖四条 case），"
                "test_entry_wiring 同时证明 drawing.validate_machine 真跑到该判据；散文词不再产生 finding"
            ),
        }
    ]

    # ---------------------------------------------------------------- T02
    t02 = tasks["T02"]
    t02["steps"] = [
        step(
            1,
            "执行 CreatedCoverage c1：已存在文件的测试方法按 AST 判存在，方法缺失仍拒",
            "tests.test_m5c_rules.CreatedCoverage.test_c1 退出 0；AC-150/c1；E_CREATED_COVERAGE 由断言直接给出",
            "C-06",
            "{python} -m unittest tests.test_m5c_rules.CreatedCoverage.test_c1",
        ),
        step(
            2,
            "执行 CreatedCoverage c2：created 覆盖但尚未创建时放行，只判路径与创建顺序",
            "tests.test_m5c_rules.CreatedCoverage.test_c2 退出 0；AC-150/c2 由断言直接给出",
            "C-07",
            "{python} -m unittest tests.test_m5c_rules.CreatedCoverage.test_c2",
        ),
        step(
            3,
            "执行 CreatedCoverage c3：文件不存在且无 created 覆盖时拒绝",
            "tests.test_m5c_rules.CreatedCoverage.test_c3 退出 0；AC-150/c3；E_CREATED_COVERAGE 由断言直接给出",
            "C-08",
            "{python} -m unittest tests.test_m5c_rules.CreatedCoverage.test_c3",
        ),
        step(
            4,
            "执行 CreatedCoverage c4：引用文件由更晚的任务创建时拒绝",
            "tests.test_m5c_rules.CreatedCoverage.test_c4 退出 0；AC-150/c4；E_CREATED_COVERAGE 由断言直接给出",
            "C-09",
            "{python} -m unittest tests.test_m5c_rules.CreatedCoverage.test_c4",
        ),
        step(
            5,
            "一次跑完 CreatedCoverage 整个测试类：c1…c4 汇总",
            "tests.test_m5c_rules.CreatedCoverage 退出 0：c1…c4 全绿",
            "C-16",
            "{python} -m unittest tests.test_m5c_rules.CreatedCoverage",
        ),
        step(
            6,
            "在隔离副本里跑真实入口 drawing.check_file：@7 正例 0 finding，缺 created 覆盖反例断言 E_CREATED_COVERAGE",
            "dispatch/A1-DRW-0018/run/test_entry_w02.py 退出 0：clean @7 0 finding；反例 /tasks/0/steps/2/run/cmd 报 E_CREATED_COVERAGE",
            "C-20",
            "{python} -m unittest dispatch/A1-DRW-0018/run/test_entry_w02.py",
        ),
    ]
    t02["done_when"]["evidence"] = ["C-06", "C-07", "C-08", "C-09", "C-16", "C-20"]
    for deliverable in t02["deliverables"]:
        owner = {
            "D-03": "drawing_checks",
            "D-04": "T02",
            "D-10": "T02",
        }[deliverable["id"]]
        deliverable["infrastructure"] = infra(owner)
    t02["expected"] = [
        {
            "id": "X-02",
            "kind": "machine",
            "run": "C-16",
            "assert": "CreatedCoverage 类 c1…c4 由同一命令一次跑完全绿（四条 case 不再由单条 c4 冒充）",
        },
        {
            "id": "X-05",
            "kind": "machine",
            "run": "C-20",
            "assert": (
                "W-02 真实入口（隔离副本 drawing.check_file）：干净 @7 夹具 0 finding；"
                "缺 created 覆盖的反例由断言给出 E_CREATED_COVERAGE"
            ),
        },
    ]

    # ---------------------------------------------------------------- T03
    t03 = tasks["T03"]
    t03["steps"] = [
        step(
            1,
            "执行 SchemaPromotion c1：新图以 @6/@5/@1 首次注册，注册门断言 E_CHECK_MISSING /schema",
            "tests.test_m5c_rules.SchemaPromotion.test_c1 退出 0；AC-151/c1；E_CHECK_MISSING /schema 由断言直接给出",
            "C-11",
            "{python} -m unittest tests.test_m5c_rules.SchemaPromotion.test_c1",
        ),
        step(
            2,
            "执行 SchemaPromotion c2：新图以 @7 首次注册放行，同一块换 @6 仍拒",
            "tests.test_m5c_rules.SchemaPromotion.test_c2 退出 0；AC-151/c2 由断言直接给出",
            "C-12",
            "{python} -m unittest tests.test_m5c_rules.SchemaPromotion.test_c2",
        ),
        step(
            3,
            "执行 SchemaPromotion c3：已注册 @6 不回溯，在隔离夹具里走 drawing.check_file 真实全链",
            "tests.test_m5c_rules.SchemaPromotion.test_c3 退出 0；AC-151/c3；隔离夹具 0 finding 且重放不追加注册事件",
            "C-13",
            "{python} -m unittest tests.test_m5c_rules.SchemaPromotion.test_c3",
        ),
        step(
            4,
            "执行 SchemaPromotion c4：@7 图缺 do/intent/expect 时报 E_STEP_INTENT",
            "tests.test_m5c_rules.SchemaPromotion.test_c4 退出 0；AC-151/c4；E_STEP_INTENT 由断言直接给出",
            "C-14",
            "{python} -m unittest tests.test_m5c_rules.SchemaPromotion.test_c4",
        ),
        step(
            5,
            "执行 SchemaPromotion c5：已注册 (id, revision) 以 @6 重新注册被拒",
            "tests.test_m5c_rules.SchemaPromotion.test_c5 退出 0；AC-151/c5；E_CHECK_MISSING 由断言直接给出",
            "C-15",
            "{python} -m unittest tests.test_m5c_rules.SchemaPromotion.test_c5",
        ),
        step(
            6,
            "一次跑完 SchemaPromotion 整个测试类（注册门真实入口 EP-02）：@7 正例、@6 反例、隔离夹具全链",
            "tests.test_m5c_rules.SchemaPromotion 退出 0：AC-151/c1…c5 全绿；E_CHECK_MISSING 与 E_STEP_INTENT 由断言直接给出",
            "C-17",
            "{python} -m unittest tests.test_m5c_rules.SchemaPromotion",
        ),
        step(
            7,
            "核对 skill 教学与工具判据不漂移（REQ-126 的 skill 教学配套）",
            "tests.test_skill_tutorial_matches_tool 退出 0；skills/codist-flow/SKILL.md 教学与 DRAWING_CODES 一致；核对结果见 dispatch/DRW-0018/T03/receipt.md",
            "C-18",
            "{python} -m unittest tests.test_skill_tutorial_matches_tool",
        ),
        step(
            8,
            "复跑迁移后的 M5B 规则测试类，核对夹具迁移清单（REQ-126 的夹具迁移配套）",
            "tests.test_m5b_checks.CreatedCoverage 与 tests.test_m5b_checks.TechSubset 退出 0；迁移清单见 dispatch/DRW-0018/T03/receipt.md 的夹具迁移表",
            "C-19",
            "{python} -m unittest tests.test_m5b_checks.CreatedCoverage tests.test_m5b_checks.TechSubset",
        ),
    ]
    t03["done_when"] = {
        "evidence": [
            "C-11",
            "C-12",
            "C-13",
            "C-14",
            "C-15",
            "C-17",
            "C-18",
            "C-19",
        ],
        "materials": [
            "dispatch/DRW-0018/T03/receipt.md 的夹具迁移表（字面量 @6→@7 10 处 / 8 个文件 + 静态夹具重建）",
            "skills/codist-flow/SKILL.md（教学）+ dispatch/DRW-0018/T03/receipt.md §2.2（核对结果）",
            "dispatch/DRW-0018/T03/run6-check.log + dispatch/RUN6/receipt.md（RUN6 收据）",
        ],
        "fail": [
            "只改常量没迁夹具",
            "对已注册 @6 图回溯判红",
        ],
    }
    for deliverable in t03["deliverables"]:
        if deliverable["id"] not in {"D-05", "D-06", "D-07"}:
            continue
        owner = {
            "D-05": "declarations",
            "D-06": "T03",
            "D-07": "T03",
        }[deliverable["id"]]
        deliverable["infrastructure"] = infra(owner)
        if deliverable["id"] == "D-06":
            deliverable["shape"] = "SchemaPromotion 五条 case（c1…c5）"
    if not any(item.get("id") == "D-11" for item in t03["deliverables"]):
        t03["deliverables"].append(
            {
                "id": "D-11",
                "kind": "artifact",
                "name": "tests/test_skill_tutorial_matches_tool.py",
                "shape": "既有 skill/码表漂移回归测试（本图只消费，不修改其断言）",
                "req_refs": ["REQ-126"],
                "infrastructure": infra("T03"),
            }
        )
    t03["expected"] = [
        {
            "id": "X-03",
            "kind": "machine",
            "run": "C-17",
            "assert": "SchemaPromotion 五条 case（c1…c5）由同一命令一次跑完全绿",
        },
        {
            "id": "X-04",
            "kind": "machine",
            "run": "C-17",
            "assert": (
                "注册门真实入口（隔离夹具）：@7 正例 c2 放行 0 finding；@6 反例 c1 断言 "
                "E_CHECK_MISSING /schema；c3 在隔离夹具走 drawing.check_file 全链 0 finding"
            ),
        },
    ]

    # ---------------------------------------------------------------- wiring
    wiring = {edge["id"]: edge for edge in block["architecture"]["wiring"]}
    wiring["W-01"].update(
        {
            "negative_case": (
                "声明未登记库或同一能力双实现时被拒（E_TECH_SUBSET）；"
                "@7 真实入口正例由 tests.test_m5c_rules.TechSubset.test_entry_wiring 走 drawing.validate_machine"
            ),
            "e2e": {
                "cmd": "{python} -m unittest tests.test_m5c_rules.TechSubset.test_entry_wiring",
                "expect_exit": 0,
            },
            "negative": {
                "cmd": "{python} -m unittest tests.test_m5c_rules.TechSubset.test_c4",
                "expect_exit": 0,
                "error_code": "E_TECH_SUBSET",
            },
        }
    )
    wiring["W-02"]["negative_case"] = "文件不存在且没有 created 覆盖的测试引用仍被拒（E_CREATED_COVERAGE）"
    wiring["W-02"]["e2e"] = {
        "cmd": "{python} -m unittest dispatch/A1-DRW-0018/run/test_entry_w02.py",
        "expect_exit": 0,
    }
    wiring["W-02"]["negative"]["error_code"] = "E_CREATED_COVERAGE"
    wiring["W-03"].update(
        {
            "from": "entrypoint:EP-02",
            "negative_case": (
                "未注册的新图以 @6 首次注册被拒（E_CHECK_MISSING /schema）；"
                "@7 正例与已注册 @6 真实全链由同一类内隔离夹具验证"
            ),
            "e2e": {
                "cmd": "{python} -m unittest tests.test_m5c_rules.SchemaPromotion",
                "expect_exit": 0,
            },
            "negative": {
                "cmd": "{python} -m unittest tests.test_m5c_rules.SchemaPromotion.test_c1",
                "expect_exit": 0,
                "error_code": "E_CHECK_MISSING",
            },
        }
    )
    wiring["W-04"].update(
        {
            "negative_case": "tech 字段不是字符串数组时结构校验拒绝（E_TYPE_MISMATCH）",
            "e2e": {
                "cmd": "{python} -m unittest tests.test_m5c_rules.TechSubset",
                "expect_exit": 0,
            },
            "negative": {
                "cmd": "{python} -m unittest tests.test_m5c_rules.TechSubset.test_c2",
                "expect_exit": 0,
                "error_code": "E_TYPE_MISMATCH",
            },
        }
    )

    # EP-02：注册门真实入口（api / unittest），W-03 从这里出发。
    # EP-01（本图 list 自检）链上外部属主只剩 T02，T03 改由 EP-02 承载。
    for entry in block["architecture"]["entrypoints"]:
        if entry.get("id") == "EP-01":
            entry["resolution_by"] = ["T02"]
    entrypoints = [
        entry for entry in block["architecture"]["entrypoints"]
        if entry.get("id") != "EP-02"
    ]
    block["architecture"]["entrypoints"] = entrypoints
    entrypoints.append(
        {
            "id": "EP-02",
            "kind": "api",
            "created_by": "T03",
            "invoke": "{python} -m unittest tests.test_m5c_rules.SchemaPromotion",
            "auth": "none",
            "limits": {"timeout_s": 120},
            "e2e": {
                "cmd": "{python} -m unittest tests.test_m5c_rules.SchemaPromotion",
                "expect_exit": 0,
            },
        }
    )

    now = datetime.now(TZ).replace(microsecond=0).isoformat()
    block["confirmation"] = {
        "by": "supervisor",
        "at": now,
        "capability_ref": (
            "operator@2026-11-15T23:40+08:00:夜间这一轮授权；"
            "reason=重开修复 rev3 补审 3 条 P2 + 迁 @7"
        ),
        "drawing_hash": "",
    }
    block["confirmation"]["drawing_hash"] = drawing_hash(block)

    body = json.dumps(block, ensure_ascii=False, indent=2)
    markdown = f"# DRW-0018 M5C：图纸契约提升\n\n```codist-drawing\n{body}\n```\n"
    DRAWING.write_text(markdown, encoding="utf-8", newline="\n")
    print("written", DRAWING, "drawing_hash", block["confirmation"]["drawing_hash"])


if __name__ == "__main__":
    main()
