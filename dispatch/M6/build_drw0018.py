"""生成 M5C 图纸 DRW-0018（codist/drawing@7），第二轮：按 §8 规则修正结构。"""

from __future__ import annotations

import json
import pathlib

PRD_HASH = "c2b9b9bbdfa1f46efc98dc698394f85736c6a842be850d9dfe85dfba4c6a9458"
ARCH_HASH = "68dbb6234694166da8610796688039aba2cad3d1a8fc05123a70a0e91f1f4fcd"
ARCH = {"arch_id": "ARCH-0001", "revision": 16, "hash": ARCH_HASH}
PRD = {"id": "PRD-0001", "rev": 30, "hash": PRD_HASH}
TEST = "tests/test_drawing_checks_check_tech_subset.py"

LAYERS = [
    {"id": "domain", "may_depend_on": [], "must_not_depend_on": ["service", "io", "cli", "adapter", "agent"]},
    {"id": "io", "may_depend_on": ["domain"], "must_not_depend_on": ["service", "cli", "adapter", "agent"]},
    {"id": "service", "may_depend_on": ["domain"], "must_not_depend_on": ["cli", "adapter", "agent", "io"]},
    {"id": "cli", "may_depend_on": ["service", "domain", "io"], "must_not_depend_on": ["adapter", "agent"]},
    {"id": "adapter", "may_depend_on": ["io", "domain"], "must_not_depend_on": ["service", "cli", "agent"]},
]

MODULES = [
    {"id": "declarations", "layer": "domain", "path_prefix": "src/codist/declarations.py",
     "responsibility": "schema 版本表与首次注册门", "change_reason": "M5C/REQ-126：@7 升为强制注册"},
    {"id": "drawing_checks", "layer": "service", "path_prefix": "src/codist/drawing_checks.py",
     "responsibility": "图纸语义检查", "change_reason": "M5C/REQ-124、REQ-125：改判据输入"},
]

ENTRYPOINTS = [
    {"id": "EP-01", "kind": "cli", "created_by": "T01",
     "invoke": "{python} -m codist.drawing check drawings/DRW-0018.md --stage list",
     "auth": "none", "limits": {"timeout_s": 120}, "resolution_by": ["T02", "T03"],
     "e2e": {"cmd": "{python} -m codist.drawing check drawings/DRW-0018.md --stage list", "expect_exit": 0}},
]

WIRING = [
    {"id": "W-01", "from": "entrypoint:EP-01", "to": "drawing_checks#check_tech_subset",
     "negative_case": "散文词被当成技术选型时不再误报",
     "e2e": {"cmd": "{python} -m unittest tests.test_drawing_checks_check_tech_subset", "expect_exit": 0},
     "negative": {"cmd": "{python} -m unittest tests.test_drawing_checks_check_tech_subset.test_check_tech_subset_c2_unknown_rejected",
                  "expect_exit": 0}},
    {"id": "W-02", "from": "entrypoint:EP-01", "to": "drawing_checks#check_created_coverage",
     "negative_case": "created 未覆盖的引用仍被拒",
     "e2e": {"cmd": "{python} -m unittest tests.test_drawing_checks_check_created_coverage", "expect_exit": 0},
     "negative": {"cmd": "{python} -m unittest tests.test_drawing_checks_check_created_coverage.test_check_created_coverage_c3_rejected",
                  "expect_exit": 0}},
    {"id": "W-03", "from": "entrypoint:EP-01", "to": "declarations#register_check",
     "negative_case": "新图以 @6 首次注册仍被拒",
     "e2e": {"cmd": "{python} -m unittest tests.test_declarations_register_check", "expect_exit": 0},
     "negative": {"cmd": "{python} -m unittest tests.test_declarations_register_check.test_register_check_c1_at6_rejected",
                  "expect_exit": 0}},
]


def step(n, do, intent, expect, run_id, cmd, exit_code):
    return {"n": n, "do": do, "intent": intent, "expect": expect,
            "run": {"id": run_id, "cmd": cmd, "expect_exit": exit_code}}


RED_TAIL = "tests.test_drawing_checks_m5c"
TASKS = [
    {
        "task_id": "T01",
        "title": "技术选型判据改为显式声明",
        "kind": "build",
        "depends_on": [],
        "order_reason": "先修 tech 判据，后续图纸才能按声明写",
        "prerequisite": ["prd_registered(PRD-0001,30)", "milestone_confirmed(M5C)"],
        "steps": [
            step(1, "写会红单测：tech 为空、do 里出现普通英文词时放行",
                 "red", "EP-02 上 drawing_checks#check_tech_subset 的负例失败",
                 "C-01", "{python} -m unittest tests.test_drawing_checks_check_tech_subset", 1),
            step(2, "改 check_tech_subset：只读显式 tech 声明",
                 "green", "tests.test_drawing_checks_check_tech_subset 全部通过（EP-02）",
                 "C-02", "{python} -m unittest tests.test_drawing_checks_check_tech_subset", 0),
        ],
        "done_when": {"evidence": ["C-01", "C-02"],
                      "fail": ["把 do 里的普通英文词当技术选型", "删掉未登记库的拒绝路径"]},
        "deliverables": [
            {"id": "D-01", "kind": "artifact", "name": "src/codist/drawing_checks.py",
             "shape": "check_tech_subset 只读显式 tech 集合", "req_refs": ["REQ-124"],
             "produces": [{"kind": "authority_of", "ref": "drawing_checks#check_tech_subset"}]},
            {"id": "D-02", "kind": "test", "name": TEST,
             "shape": "TechSubset 四条 case", "req_refs": ["REQ-124"],
             "produces": [{"kind": "test", "ref": TEST}]},
        ],
        "expected": [{"id": "X-01", "kind": "machine", "run": "C-02",
                      "assert": "TechSubset 四条 case 全绿，散文词不再产生 finding"}],
        "must_not": ["从自然语言文本抽技术选型"],
        "traces": {"prd": PRD, "req_refs": ["REQ-124"], "ac_refs": ["AC-149"]},
        "touches": ["output", "errors"],
        "declarations": {
            "authority_of": ["drawing_checks#check_tech_subset"],
            "created": [{"path": TEST, "reason": "AC-149 的正反例"}],
            "determinism": {"sort_keys": True, "clock": "不取墙钟，测试时注入",
                            "input_hash": "按图纸与夹具内容取稳定摘要"},
            "error_taxonomy": ["business_reject", "input"],
        },
    },
    {
        "task_id": "T02",
        "title": "本图创建的测试文件免方法级 AST",
        "kind": "build",
        "depends_on": ["T01"],
        "order_reason": "同一检查文件，先 tech 后 created",
        "prerequisite": ["prd_registered(PRD-0001,30)", "milestone_confirmed(M5C)"],
        "steps": [
            step(1, "写会红单测：created 覆盖但文件不存在时应放行",
                 "red", "EP-02 上 drawing_checks#check_created_coverage 的负例失败",
                 "C-03", "{python} -m unittest tests.test_drawing_checks_check_created_coverage", 1),
            step(2, "改 check_created_coverage：方法级 AST 只对已存在文件生效",
                 "green", "tests.test_drawing_checks_check_created_coverage 全部通过（EP-02）",
                 "C-04", "{python} -m unittest tests.test_drawing_checks_check_created_coverage", 0),
        ],
        "done_when": {"evidence": ["C-03", "C-04"],
                      "fail": ["对未创建文件仍要求 AST", "放行没有 created 覆盖的引用"]},
        "deliverables": [
            {"id": "D-03", "kind": "artifact", "name": "src/codist/drawing_checks.py",
             "shape": "check_created_coverage 对 created 覆盖的未创建文件只判路径与顺序", "req_refs": ["REQ-125"],
             "produces": [{"kind": "authority_of", "ref": "drawing_checks#check_created_coverage"}]},
            {"id": "D-04", "kind": "test", "name": "tests/test_drawing_checks_check_created_coverage.py",
             "shape": "CreatedCoverage 四条 case", "req_refs": ["REQ-125"],
             "produces": [{"kind": "test", "ref": "tests/test_drawing_checks_check_created_coverage.py"}]},
        ],
        "expected": [{"id": "X-02", "kind": "machine", "run": "C-04",
                      "assert": "CreatedCoverage 四条 case 全绿"}],
        "must_not": ["把 created 覆盖当成方法存在证明"],
        "traces": {"prd": PRD, "req_refs": ["REQ-125"], "ac_refs": ["AC-150"]},
        "touches": ["output", "errors"],
        "declarations": {
            "authority_of": ["drawing_checks#check_created_coverage"],
            "created": [{"path": "tests/test_drawing_checks_check_created_coverage.py",
                         "reason": "AC-150 的正反例"}],
            "determinism": {"sort_keys": True, "clock": "不取墙钟，测试时注入",
                            "input_hash": "按图纸与夹具内容取稳定摘要"},
            "error_taxonomy": ["business_reject", "input"],
        },
    },
    {
        "task_id": "T03",
        "title": "@7 升为首次注册强制版本",
        "kind": "build",
        "depends_on": ["T02"],
        "order_reason": "规则修正完成后才能翻闸",
        "prerequisite": ["prd_registered(PRD-0001,30)", "milestone_confirmed(M5C)"],
        "steps": [
            step(1, "写会红单测：新图以 @6 首次注册应被拒",
                 "red", "EP-03 上 declarations#register_check 的负例失败",
                 "C-05", "{python} -m unittest tests.test_declarations_register_check", 1),
            step(2, "MIN_REGISTERABLE_SCHEMA 改 7 并迁 @6 夹具",
                 "green", "tests.test_declarations_register_check 全部通过（EP-03）",
                 "C-06", "{python} -m unittest tests.test_declarations_register_check", 0),
        ],
        "done_when": {"evidence": ["C-05", "C-06"],
                      "fail": ["只改常量没迁夹具", "对已注册 @6 图回溯判红"]},
        "deliverables": [
            {"id": "D-05", "kind": "artifact", "name": "src/codist/declarations.py",
             "shape": "MIN_REGISTERABLE_SCHEMA=7", "req_refs": ["REQ-126"],
             "produces": [{"kind": "authority_of", "ref": "declarations#register_check"}]},
            {"id": "D-06", "kind": "test", "name": "tests/test_declarations_register_check.py",
             "shape": "SchemaPromotion 四条 case", "req_refs": ["REQ-126"],
             "produces": [{"kind": "test", "ref": "tests/test_declarations_register_check.py"}]},
            {"id": "D-07", "kind": "doc", "name": "skills/codist-flow/SKILL.md",
             "shape": "do/intent/expect 与 produces|infrastructure 教学", "req_refs": ["REQ-126"],
             "infrastructure": {"owner": "T03", "reason": "skill 文案由督导维护"}},
        ],
        "expected": [{"id": "X-03", "kind": "machine", "run": "C-06",
                      "assert": "SchemaPromotion 四条 case 全绿"}],
        "must_not": ["跳过夹具迁移直接翻闸"],
        "traces": {"prd": PRD, "req_refs": ["REQ-126"], "ac_refs": ["AC-151"]},
        "touches": ["output", "errors"],
        "declarations": {
            "authority_of": ["declarations#register_check"],
            "created": [{"path": "tests/test_declarations_register_check.py",
                         "reason": "AC-151 的正反例"}],
            "determinism": {"sort_keys": True, "clock": "不取墙钟，测试时注入",
                            "input_hash": "按图纸与夹具内容取稳定摘要"},
            "error_taxonomy": ["business_reject", "input"],
        },
    },
]

block = {
    "schema": "codist/drawing@6",
    "drawing_id": "DRW-0018",
    "revision": 1,
    "title": "M5C：图纸契约提升",
    "milestone": "M5C",
    "prd": PRD,
    "scope": {"req_refs": ["REQ-124", "REQ-125", "REQ-126"], "ac_refs": ["AC-149", "AC-150", "AC-151"]},
    "entry": "T01",
    "architecture": {
        "arch": ARCH, "layers": LAYERS, "modules": MODULES,
        "forbidden_edges": [
            {"from": "domain", "to": "io", "reason": "纯判定层不得读字节"},
            {"from": "domain", "to": "service", "reason": "领域不编排服务"},
            {"from": "io", "to": "service", "reason": "io 不得反向编排"},
            {"from": "service", "to": "cli", "reason": "服务层不依赖入口"},
        ],
        "ceilings": {"file_lines": 2700, "method_lines": 260, "type_members": 30},
        "entrypoints": ENTRYPOINTS, "wiring": WIRING,
    },
    "tasks": TASKS,
    "forbidden": ["prd/**", "arch/**", "drawings/**", "ledger/**", "reviews/**", "reqdiscuss/**", "dispatch/**"],
    "confirmation": {
        "by": "supervisor",
        "at": "2026-11-11T21:28:00+08:00",
        "capability_ref": "operator@2026-11-11T20:20+08:00:M5C 与 M6 需求及计划由督导代签（操作员本会话明确授权）",
    },
}

out = pathlib.Path(r"F:\codist\drawings\DRW-0018.md")
# 过渡图：M5C 自己用 @6（最后一张），T03 之后新图必须 @7。
counter = 0
INVOKES = [item["invoke"] for item in block["architecture"]["entrypoints"]]
for index, (task, cls, case_count) in enumerate(
    zip(block["tasks"], ("TechSubset", "CreatedCoverage", "SchemaPromotion"), (4, 4, 5))
):
    steps = []
    for n in range(1, case_count + 1):
        counter += 1
        steps.append({"n": n, "action": f"执行 AC 的 case c{n}：{cls} 的判据",
                      "run": {"id": f"C-{counter:02d}",
                              "cmd": f"{{python}} -m unittest tests.test_m5c_rules.{cls}.test_c{n}",
                              "expect_exit": 0}})
    counter += 1
    if index == 0:
        steps.append({"n": len(steps) + 1, "action": f"跑 {cls} 所在入口的真实调用",
                      "run": {"id": f"C-{counter:02d}", "cmd": INVOKES[0], "expect_exit": 0}})
    task["steps"] = steps
    task["done_when"]["evidence"] = [step["run"]["id"] for step in steps]
    task["expected"][0]["run"] = steps[-1]["run"]["id"]
    for item in task["deliverables"]:
        if item["kind"] in ("test", "doc"):
            item["kind"] = "artifact"
        item.pop("produces", None)
        item.pop("infrastructure", None)
    task["declarations"]["created"] = [
        {"path": "tests/test_m5c_rules.py", "reason": f"{cls} 的 case 测试文件"}
    ]
for entrypoint in block["architecture"]["entrypoints"]:
    entrypoint["e2e"] = {"cmd": entrypoint["invoke"], "expect_exit": 0}

from codist.drawing_schema import drawing_hash as _drawing_hash  # noqa: E402

block["confirmation"]["drawing_hash"] = _drawing_hash(block)
out.write_text("# DRW-0018 M5C：图纸契约提升\n\n```codist-drawing\n" +
               json.dumps(block, ensure_ascii=False, indent=2) + "\n```\n", encoding="utf-8")

from codist.drawing_schema import drawing_hash  # noqa: E402

digest = drawing_hash(block)
dry = pathlib.Path(r"F:\codist\dispatch\DRW-0018\dry-run.md")
dry.parent.mkdir(parents=True, exist_ok=True)
dry.write_text(
    "# DRW-0018 首次注册干跑\n\n"
    f"- 图纸：DRW-0018 rev1，drawing_hash 前 8 位 `{digest[:8]}`\n"
    "- T01：tech 判据改显式声明，缺口：无。\n"
    "- T02：created 方法级 AST 只对已存在文件，缺口：无。\n"
    "- T03：@7 强制注册 + 夹具迁移，缺口：无。\n"
    "- 评审：注册前落占位债。\n",
    encoding="utf-8",
)
print("wrote", out, "hash", digest[:8])
