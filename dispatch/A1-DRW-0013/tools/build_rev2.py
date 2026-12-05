"""构造 DRW-0013 rev2（codist/drawing@7）机器块并写回 drawings/DRW-0013.md。

只做确定性变换：从 rev1 快照读块，改 schema/revision/pin/layers/deliverables/steps/
wiring/T04/T07，重算 confirmation.drawing_hash 后写盘。散文的少量同步修改在这里
按字面替换，失败即抛异常（不静默放过）。
"""
from __future__ import annotations

import copy
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist.drawing import read_document  # noqa: E402
from codist.declarations import drawing_hash  # noqa: E402

PRD_REV = 33
PRD_HASH = "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"
ARCH_REV = 19
ARCH_HASH = "9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d"
CAPABILITY_REF = "operator@2026-11-18T05:35+08:00:A1-continue-DRW-0013#milestone-override"
REV1 = ROOT / "dispatch/A1-DRW-0013/DRW-0013.rev1.md"
TARGET = ROOT / "drawings/DRW-0013.md"
MARKER = "```codist-drawing\n"

#: 任务交付物 → infrastructure.owner（模块 id 或任务 id）。
OWNERS = {
    "src/codist/checklist.py": "checklist",
    "src/codist/prd_revision.py": "prd_revision",
    "src/codist/evaluate.py": "evaluate",
    "src/codist/prd_duplicates.py": "prd_duplicates",
    "src/codist/arch_review.py": "arch_review",
    "docs/capability-baseline.json": "T01",
    "tests/test_code_capability_trace.py": "T01",
    "tests/fixtures/capability-trace/": "T01",
    "tests/test_prd_revision_impact.py": "T02",
    "tests/fixtures/prd-revision-impact/": "T02",
    "tests/test_prd_revision.py": "T02",
    "tests/test_evaluate.py": "T03",
    "tests/fixtures/evaluate/": "T03",
    "tests/test_req_atomicity.py": "T04",
    "tests/test_req_architecture_fit.py": "T04",
    "tests/fixtures/prd-review/": "T04",
    "tests/fixtures/prd-review/bad/": "T04",
    "tests/test_hidden_requirements.py": "T05",
    "tests/test_blind_extraction.py": "T05",
    "tests/fixtures/hidden-review/": "T05",
    "tests/fixtures/blind-extraction/": "T05",
    "tests/test_arch_novice.py": "T06",
    "tests/fixtures/arch-novice/": "T06",
    "dispatch/DRW-0013/T07/receipt.md": "T07",
    "reviews/PRD-0001.rev17.review.json": "T07",
    "reviews/PRD-0001.rev17.review.md": "T07",
    "dispatch/DRW-0013/T07/codex-review.md": "T07",
    "dispatch/A1-DRW-0013/prd-review.md": "T07",
}

#: 29 步的 do / intent / expect（key = (task_id, run.id)）。
STEP_TEXT = {
    ("T01", "C-01"): (
        "跑能力棘轮的四组反例与基线正例：tests.test_code_capability_trace 整个模块",
        "green",
        "C-01 退出 0：`tests/test_code_capability_trace.py` 全绿——基线 == 当前枚举、未认领新能力/整批登记/第 11 条 infrastructure 三类反例都被拒，基线内条目不受影响",
    ),
    ("T01", "C-02"): (
        "跑 EP-01：注册前能力棘轮在候选图上放行",
        "green",
        "C-02 退出 0：`{python} -m codist.drawing check --stage list dispatch/M3/B1c/DRW-0013.candidate.md --root .` 输出 pass，strict 下无 finding",
    ),
    ("T02", "C-01"): (
        "跑七类影响面的正/反例：tests.test_prd_revision_impact 整个模块",
        "green",
        "C-01 退出 0：`tests/test_prd_revision_impact.py` 全绿——七类变化逐类命中并点名 REQ，只改措辞不标失效",
    ),
    ("T02", "C-02"): (
        "跑 EP-02：夹具根上只读扫描并输出 impact 段",
        "green",
        "C-02 退出 0：`{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision-impact` 输出 pass，impact 段列出七类",
    ),
    ("T02", "C-03"): (
        "回归：既有三类 changed_refs 的语义不变",
        "green",
        "C-03 退出 0：`tests/test_prd_revision.py` 全绿（既有文件，本图只消费）——既有三类 changed_refs 判定不变，七类是纯增量",
    ),
    ("T03", "C-01"): (
        "跑确定性、pending 清单与只读性：tests.test_evaluate 整个模块",
        "green",
        "C-01 退出 0：`tests/test_evaluate.py` 全绿——双跑字节一致、重复 REQ 进 `review.pending[]`（有差距仍退 0）、产物与账本未变",
    ),
    ("T03", "C-02"): (
        "跑 EP-03：评估器输出确定性 JSON",
        "green",
        "C-02 退出 0：`{python} -m codist.evaluate --root tests/fixtures/evaluate --json` 输出按键排序的 JSON，machine 8/8、pending 2 条",
    ),
    ("T03", "C-03"): (
        "证明报告路径对可报告差距仍退 0：重复 REQ 进 pending 而 machine 全绿",
        "green",
        "C-03 退出 0：`tests.test_evaluate.PendingReviewTest.test_mergeable_duplicate_is_pending_while_machine_is_green` 通过——machine.failed=0 且 pending 点名 REQ-921/REQ-922",
    ),
    ("T04", "C-01"): (
        "跑原子性候选与结论门：tests.test_req_atomicity 整个模块",
        "green",
        "C-01 退出 0：`tests/test_req_atomicity.py` 全绿——候选可复现、缺结论被拒、写“不需要拆并+理由”放行",
    ),
    ("T04", "C-02"): (
        "跑架构契合 warning 与 rule/结论门：tests.test_req_architecture_fit 整个模块",
        "green",
        "C-02 退出 0：`tests/test_req_architecture_fit.py` 全绿——未知模块/层/码只 warning；缺 rule 或结论被拒；驳回无欠账被拒",
    ),
    ("T04", "C-03"): (
        "跑 EP-04：合法评审记录上的原子性与架构契合报告",
        "green",
        "C-03 退出 0：`{python} -m codist.evaluate --root tests/fixtures/prd-review --record tests/fixtures/prd-review/record.json --json` 输出完整结论，architecture_warnings 可见",
    ),
    ("T05", "C-01"): (
        "跑中间能力归宿与产物对账：tests.test_hidden_requirements 整个模块",
        "green",
        "C-01 退出 0：`tests/test_hidden_requirements.py` 全绿——能力无主被拒、有归宿放行、评估器输出含该条",
    ),
    ("T05", "C-02"): (
        "跑独立抽取复核与差异复现：tests.test_blind_extraction 整个模块",
        "green",
        "C-02 退出 0：`tests/test_blind_extraction.py` 全绿——四种坏复核记录被拒，逐条处置后放行，差异清单双跑一致",
    ),
    ("T05", "C-03"): (
        "跑 EP-05：合法记录上的报告输出",
        "green",
        "C-03 退出 0：`{python} -m codist.evaluate --root tests/fixtures/hidden-review --record tests/fixtures/hidden-review/record.json --json` 输出 capabilities 与 `review.extraction_diff`，pending 为空",
    ),
    ("T06", "C-01"): (
        "跑问答形状、成本卡与 minimal 门槛：tests.test_arch_novice 整个模块",
        "green",
        "C-01 退出 0：`tests/test_arch_novice.py` 全绿——四类拒绝与“全按推荐”落默认都成立，双跑输出一致",
    ),
    ("T06", "C-02"): (
        "跑 EP-06：问答记录的确定性报告",
        "green",
        "C-02 退出 0：`{python} -m codist.evaluate --root tests/fixtures/arch-novice --record tests/fixtures/arch-novice/record.json --json` 输出确定性 JSON，缺成本卡的反例退 2",
    ),
    ("T07", "C-01"): ("跑 EP-01 e2e：注册前能力棘轮", "green", "C-01 退出 0：`{python} -m codist.drawing check --stage list dispatch/M3/B1c/DRW-0013.candidate.md --root .` 输出 pass"),
    ("T07", "C-02"): ("跑 EP-02 e2e：升版影响面扫描", "green", "C-02 退出 0：`{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision-impact` 输出 pass"),
    ("T07", "C-03"): ("跑 EP-03 e2e：评估器确定性 JSON", "green", "C-03 退出 0：`{python} -m codist.evaluate --root tests/fixtures/evaluate --json` 输出 machine 8/8 的 JSON"),
    ("T07", "C-04"): ("跑 EP-04 e2e：原子性与架构契合门", "green", "C-04 退出 0：`{python} -m codist.evaluate --root tests/fixtures/prd-review --record tests/fixtures/prd-review/record.json --json` 输出完整结论"),
    ("T07", "C-05"): ("跑 EP-05 e2e：中间能力与盲抽取", "green", "C-05 退出 0：`{python} -m codist.evaluate --root tests/fixtures/hidden-review --record tests/fixtures/hidden-review/record.json --json` 输出 capabilities 与 extraction_diff"),
    ("T07", "C-06"): ("跑 EP-06 e2e：非专家问答与 minimal", "green", "C-06 退出 0：`{python} -m codist.evaluate --root tests/fixtures/arch-novice --record tests/fixtures/arch-novice/record.json --json` 输出确定性 JSON"),
    ("T07", "C-07"): ("复跑 AC-82 的机器门", "green", "C-07 退出 0：`tests.test_code_capability_trace` 全绿"),
    ("T07", "C-08"): ("复跑 AC-85 的机器门", "green", "C-08 退出 0：`tests.test_prd_revision_impact` 全绿"),
    ("T07", "C-09"): ("复跑 AC-87 的机器门", "green", "C-09 退出 0：`tests.test_evaluate` 全绿"),
    ("T07", "C-10"): ("复跑 AC-97 的机器门", "green", "C-10 退出 0：`tests.test_req_atomicity` 全绿"),
    ("T07", "C-11"): ("复跑 AC-98 的机器门", "green", "C-11 退出 0：`tests.test_req_architecture_fit` 全绿"),
    ("T07", "C-12"): ("复跑 AC-99 的机器门", "green", "C-12 退出 0：`tests.test_hidden_requirements` 全绿"),
    ("T07", "C-13"): ("复跑 AC-100 的机器门", "green", "C-13 退出 0：`tests.test_blind_extraction` 全绿"),
    ("T07", "C-14"): ("复跑 AC-108 的机器门", "green", "C-14 退出 0：`tests.test_arch_novice` 全绿"),
}

#: wiring negative：命令 / 期望退出 / 已登记拒绝码 / 断开时证明什么。
NEGATIVES = {
    "W-01": (
        "{python} -m codist.drawing check --stage list tests/fixtures/capability-trace/bad/drawings/DRW-9001.md --root tests/fixtures/capability-trace/bad",
        2, "E_DELIVERABLE_NO_REQ",
        "W-01 断开时注册前的能力棘轮不跑，未认领的码/开关可以蒙混过关；这条 CLI 负例以 E_DELIVERABLE_NO_REQ 拒绝未认领能力",
    ),
    "W-02": (
        "{python} -m codist.drawing check --stage list tests/fixtures/capability-trace/bad/drawings/DRW-9001.md --root tests/fixtures/capability-trace/bad",
        2, "E_DELIVERABLE_NO_REQ",
        "W-02 断开时棘轮判定没被调用，基线、整批登记与 owner 预算三条规则同时失效；同一条命令同时证明 W-01/W-02：一次 CLI 拒绝同时经过 check_capabilities 与 capability_ratchet",
    ),
    "W-03": (
        "{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision-impact/bad",
        2, "E_PRD_HASH_MISMATCH",
        "W-03 断开时 scan 不报七类影响面，升版影响面漏报无人发现；负例以 E_PRD_HASH_MISMATCH 点名 scope 命中的旧图",
    ),
    "W-04": (
        "{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision-impact/bad",
        2, "E_PRD_HASH_MISMATCH",
        "W-04 断开时七类差异算不出来，changed_refs 空也照样放行；同一条命令同时证明 W-03/W-04：输出里的七类 impact 段与命中判定来自同一份 scan_impact/impact_report 结果",
    ),
    "W-05": (
        "{python} -m codist.evaluate --root tests/fixtures/prd-review --record tests/fixtures/prd-review/bad/record.json --json",
        2, "E_DECISION_INCOMPLETE",
        "W-05 断开时 EP-03 不再经过 run_chain，坏记录的 findings 不会在构造报告前被拒；负例以 E_DECISION_INCOMPLETE 退出 2",
    ),
    "W-06": (
        "{python} -m unittest tests.test_evaluate.DeterminismTest.test_report_is_sorted_json_without_timestamps_or_absolute_paths",
        0, "E_FIELD_MISSING",
        "W-06 断开时报告没有 machine.total/passed/failed/pass_rate（machine_pass_rate 不再合并汇总），该测试的 assertEqual(machine.total, 8) 与 pass_rate=1.0 直接红；负例是字段断言、本身不打印拒绝码，E_FIELD_MISSING 是该缺失类的已登记码",
    ),
    "W-07": (
        "{python} -m unittest tests.test_evaluate.DeterminismTest.test_same_input_twice_is_byte_identical",
        0, "E_TYPE_MISMATCH",
        "W-07 断开时 report_json 不再产出确定性字节（同一输入两次不同或不是 JSON 文本），该测试的 assertEqual(first.encode(), second.encode()) 直接红；负例是字节断言、本身不打印拒绝码，E_TYPE_MISMATCH 是输出形状类的已登记码",
    ),
    "W-08": (
        "{python} -m codist.evaluate --root tests/fixtures/prd-review/bad --record tests/fixtures/prd-review/bad/record.json --json",
        2, "E_DECISION_INCOMPLETE",
        "W-08 断开时原子性候选门不跑：坏记录的结论空缺不再被拒；负例以 E_DECISION_INCOMPLETE 退出 2",
    ),
    "W-09": (
        "{python} -m codist.evaluate --root tests/fixtures/prd-review/bad --record tests/fixtures/prd-review/bad/record.json --json",
        2, "E_DECISION_INCOMPLETE",
        "W-09 断开时候选没有结论也放行，AC-97 的拒绝路径不存在；同一条命令同时证明 W-08/W-09：报告路径与注册口共用 review_gate_atomicity→review_record_atomicity",
    ),
    "W-10": (
        "{python} -m unittest tests.test_req_atomicity.ProductionCallTest.test_wrapper_calls_candidate_generator_and_conclusion_gate",
        0, "E_DECISION_MISSING",
        "W-10 断开时 review_gate_atomicity 不再生成候选，“缺 REQ-42 结论”会消失；负例用该测试断言 E_DECISION_MISSING，候选生成本身不产生拒绝码",
    ),
    "W-11": (
        "{python} -m codist.evaluate --root tests/fixtures/prd-review/bad --record tests/fixtures/prd-review/bad/arch-fit/record.json --json",
        2, "E_DECISION_INCOMPLETE",
        "W-11 断开时 rule 编号与架构结论缺项无人判；负例以 E_DECISION_INCOMPLETE 退出 2",
    ),
    "W-12": (
        "{python} -m unittest tests.test_req_architecture_fit.ProductionCallTest.test_report_consumes_fit_warnings",
        0, "E_DECISION_INCOMPLETE",
        "W-12 断开时 fit_findings 不再被 report 调用，unknown 引用的 warning 从 architecture_warnings 消失；REQ-79 只告警不阻断，所以负例是“报告字段消失”的断言而不是退出码 2；E_DECISION_INCOMPLETE 是 arch-fit 缺 rule/结论类的已登记码",
    ),
    "W-13": (
        "{python} -m unittest tests.test_hidden_requirements.ProductionCallTest.test_wrapper_calls_capability_and_blind_validators",
        0, "E_DELIVERABLE_NO_REQ",
        "W-13 断开时 review_gate_capabilities 不再调 review_record_capabilities：该测试在有效图纸上给出 queue 无生产者的记录，断言包装函数返回 E_DELIVERABLE_NO_REQ；注册口用同一 findings 拒绝，报告路径对可报告差距仍退 0（见 T03/C-01）",
    ),
    "W-14": (
        "{python} -m unittest tests.test_hidden_requirements.CapabilityRecordTest.test_capability_without_producer_is_rejected",
        0, "E_DELIVERABLE_NO_REQ",
        "W-14 断开时纯函数 review_record_capabilities 不再对账生产者：该测试直接断言 queue 无生产者时返回 E_DELIVERABLE_NO_REQ",
    ),
    "W-15": (
        "{python} -m codist.evaluate --root tests/fixtures/hidden-review/bad --record tests/fixtures/hidden-review/bad/blind/record.json --json",
        2, "E_DECISION_INCOMPLETE",
        "W-15 断开时无复核记录、晚于注册、差异未按闭集处置三种情况都不拒；负例以 E_DECISION_INCOMPLETE 退出 2",
    ),
    "W-16": (
        "{python} -m unittest tests.test_blind_extraction.ExtractionDiffReportTest.test_report_contains_the_wrapper_extraction_diff",
        0, "E_DECISION_INCOMPLETE",
        "W-16 断开时 review_gate_capabilities 不再复算 extraction_diff，报告 review.extraction_diff 变空；负例用该测试的报告字段断言；E_DECISION_INCOMPLETE 是差异不符/未处置类的已登记码",
    ),
    "W-17": (
        "{python} -m codist.evaluate --root tests/fixtures/arch-novice/bad --record tests/fixtures/arch-novice/bad/record.json --json",
        2, "E_DECISION_MISSING",
        "W-17 断开时非专家问答与 minimal 的判据不跑；负例以 E_DECISION_MISSING 退出 2",
    ),
    "W-18": (
        "{python} -m codist.evaluate --root tests/fixtures/arch-novice/bad --record tests/fixtures/arch-novice/bad/novice/record.json --json",
        2, "E_FIELD_OUT_OF_RANGE",
        "W-18 断开时问超过 5 个问题、缺成本卡、无 driver 上高档都不拒；负例以 E_FIELD_OUT_OF_RANGE 退出 2",
    ),
    "W-19": (
        "{python} -m codist.evaluate --root tests/fixtures/arch-novice/bad --record tests/fixtures/arch-novice/bad/minimal/record.json --json",
        2, "E_DECISION_MISSING",
        "W-19 断开时 minimal 的并发/部署必填与豁免理由没人核；负例以 E_DECISION_MISSING 退出 2",
    ),
}


def load(path: Path) -> tuple[str, dict]:
    text = path.read_text(encoding="utf-8")
    start = text.index(MARKER) + len(MARKER)
    end = text.index("\n```", start)
    return text, json.loads(text[start:end])


def dump(block: dict) -> str:
    return json.dumps(block, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def main() -> int:
    text, block = load(REV1)
    block = copy.deepcopy(block)
    block["schema"] = "codist/drawing@7"
    block["revision"] = 2
    block["prd"] = {"id": "PRD-0001", "rev": PRD_REV, "hash": PRD_HASH}
    block["architecture"]["arch"] = {
        "arch_id": "ARCH-0001", "revision": ARCH_REV, "hash": ARCH_HASH,
    }
    block["architecture"]["layers"] = [
        {"id": "domain", "may_depend_on": [],
         "must_not_depend_on": ["service", "io", "cli", "adapter", "agent"]},
        {"id": "service", "may_depend_on": ["domain"],
         "must_not_depend_on": ["io", "cli", "adapter", "agent"]},
        {"id": "io", "may_depend_on": ["domain"],
         "must_not_depend_on": ["service", "cli", "adapter", "agent"]},
        {"id": "cli", "may_depend_on": ["service", "domain", "io"],
         "must_not_depend_on": ["adapter", "agent"]},
        {"id": "adapter", "may_depend_on": ["io", "domain"],
         "must_not_depend_on": ["service", "cli", "agent"]},
        {"id": "agent", "may_depend_on": ["cli", "service"],
         "must_not_depend_on": ["domain", "io", "adapter"]},
    ]
    for module in block["architecture"]["modules"]:
        module["change_reason"] = (
            module["change_reason"].replace("ARCH rev3", "ARCH rev19")
        )
    for task in block["tasks"]:
        task["traces"]["prd"] = {"id": "PRD-0001", "rev": PRD_REV, "hash": PRD_HASH}

    # F1：T04 声明自己要交付的 prd_revision 符号，取得该文件的写权。
    t04 = next(t for t in block["tasks"] if t["task_id"] == "T04")
    t04["declarations"]["authority_of"].append("prd_revision#review_gate")
    # W-20 把 EP-01 的注册路径接到 T04 的 review_gate；入口按有序链声明外部属主。
    for entry in block["architecture"]["entrypoints"]:
        if entry["id"] == "EP-01":
            entry["resolution_by"] = ["T04"]

    # @7 交付物索引：每个交付物补 infrastructure{owner,reason}。
    for task in block["tasks"]:
        for deliverable in task["deliverables"]:
            name = deliverable["name"]
            owner = OWNERS.get(name)
            if owner is None:
                raise SystemExit(f"no owner for deliverable {name!r}")
            deliverable["infrastructure"] = {
                "owner": owner,
                "reason": f"交付物归宿：{name}",
            }
    # E_CREATED_COVERAGE：tests/test_prd_revision.py 是既有测试，登记为既有归宿。
    t02 = next(t for t in block["tasks"] if t["task_id"] == "T02")
    t02["deliverables"].append({
        "id": "D-04",
        "kind": "artifact",
        "name": "tests/test_prd_revision.py",
        "req_refs": ["REQ-66"],
        "shape": "既有回归测试（本图不新建、不改内容）：C-03 复用它证明既有三类 changed_refs 的语义未变，七类影响面是纯增量",
        "infrastructure": {
            "owner": "T02",
            "reason": "既有测试：C-03 复用 tests/test_prd_revision.py，不随本图创建",
        },
    })

    # 步骤三件套。
    for task in block["tasks"]:
        for step in task["steps"]:
            key = (task["task_id"], step["run"]["id"])
            if key not in STEP_TEXT:
                raise SystemExit(f"no step text for {key}")
            do_text, intent, expect = STEP_TEXT[key]
            step["do"] = do_text
            step["intent"] = intent
            step["expect"] = expect

    # F2：T03 的 C-01 已覆盖“可报告差距仍退 0”（PendingReviewTest 断言重复 REQ 进
    # pending 而 machine 全绿）；不新增步骤，保持本轮 29 步与派工事实一致。
    t05 = next(t for t in block["tasks"] if t["task_id"] == "T05")
    for expected in t05["expected"]:
        if expected["id"] == "X-03":
            expected["assert"] = (
                "C-03 退出 0：EP-05 在合法记录上输出 capabilities 与 "
                "`review.extraction_diff`；合法记录没有待处置项，`review.pending[]` 为空；"
                "能力无生产者由 C-01 的反例拒绝，不靠 pending"
            )

    # F3：T07 的独立 PRD 评审收据改到本轮新落盘、绑定当前 pin 的收据。
    t07 = next(t for t in block["tasks"] if t["task_id"] == "T07")
    d04 = next(d for d in t07["deliverables"] if d["id"] == "D-04")
    d04["name"] = "dispatch/A1-DRW-0013/prd-review.md"
    d04["shape"] = (
        "独立 PRD 评审绑定收据：绑定被评审的 PRD-0001 rev17/hash fbf19548…c1c447，"
        "并写明本轮 pin 是 rev33/hash 133accf1…c29a5；转录独立评审者（codex，read_prd=false、"
        "read_first_extraction=false）对原子性候选、架构承载、中间能力、独立抽取四段的逐条结论，"
        "并核对本图 8 REQ / 8 AC 在 rev17 与 rev33 上逐字相同（rev18+ 新增 REQ 不在本图 scope，"
        "不声称已评审）；与候选图纸的评审分开存放，X-07 点名它"
    )
    d04["infrastructure"] = {
        "owner": "T07",
        "reason": "交付物归宿：dispatch/A1-DRW-0013/prd-review.md",
    }
    t07["declarations"]["created"].append({
        "path": "dispatch/A1-DRW-0013/prd-review.md",
        "reason": "独立 PRD 评审绑定收据（本轮由 worker 落盘，不在图纸创建）",
    })
    for expected in t07["expected"]:
        if expected["id"] == "X-07":
            expected["assert"] = (
                "AC-82/85/87/97/98/99/100/108 的八条测试在 C-07..C-14 各跑一次并逐条记进 "
                "receipt.md；评审结论落进 reviews/PRD-0001.rev17.review.json 与 .md，"
                "独立 PRD 评审收据在 dispatch/A1-DRW-0013/prd-review.md：绑定被评审的 "
                "PRD-0001 rev17/hash fbf19548…c1c447，并写明本轮 pin rev33/hash "
                "133accf1…c29a5 与本图 8 REQ/8 AC 逐字相同；缺一条即收口不成立"
            )

    # wiring：逐条补 negative.error_code 与更精确的负例。
    for edge in block["architecture"]["wiring"]:
        edge_id = edge["id"]
        cmd, expect_exit, code, case = NEGATIVES[edge_id]
        edge["negative"] = {"cmd": cmd, "expect_exit": expect_exit, "error_code": code}
        edge["negative_case"] = case

    # W-20：注册路径的真实调用边（drawing check 的 full 分支 → check_milestone →
    # review_gate），同时消费 T04 的 prd_revision#review_gate 声明，避免
    # E_ORPHAN_AUTHORITY。e2e/negative 用直接驱动注册门的测试，因为 EP-01 的
    # 注册前自检是 --stage list，full 分支才走 check_milestone。
    block["architecture"]["wiring"].append({
        "id": "W-20",
        "from": "entrypoint:EP-01",
        "to": "prd_revision#review_gate",
        "e2e": {
            "cmd": "{python} dispatch/A1-DRW-0013/tools/probe_w20.py --mode entry",
            "expect_exit": 0,
        },
        "negative": {
            "cmd": "{python} dispatch/A1-DRW-0013/tools/probe_w20.py --mode disconnected",
            "expect_exit": 0,
            "error_code": "E_DECISION_MISSING",
        },
        "negative_case": "W-20 断开时 drawing check 的 full 分支不再经 check_milestone 调用 review_gate：probe 走真实 check_file→check_milestone 链，entry 模式必须出现 E_DECISION_MISSING；进程内把 review_gate 置为 no-op 后该码必须消失（disconnected 模式），证明负例到达的是入口接线而不是直接调函数",
    })

    # 历史文本里的 ARCH rev3 一律对齐到本轮 pin。
    def _replace_strings(value):
        if isinstance(value, str):
            return value.replace("ARCH rev3", "ARCH rev19")
        if isinstance(value, list):
            return [_replace_strings(item) for item in value]
        if isinstance(value, dict):
            return {key: _replace_strings(item) for key, item in value.items()}
        return value

    block = _replace_strings(block)

    # 写盘（先留 confirmation 占位，再算 hash 回填）。
    block.pop("confirmation", None)
    body = dump(block)
    start = text.index(MARKER) + len(MARKER)
    end = text.index("\n```", start)
    text = text[:start] + body.rstrip("\n") + text[end:]
    TARGET.write_text(text, encoding="utf-8", newline="\n")

    # 散文同步（字面替换，缺一即抛）。
    replacements = [
        (
            "> 本稿是 `DRW-0013` rev1 候选（`codist/drawing@6`，M3，PRD-0001 rev17，ARCH-0001 rev3）。",
            "> 本稿是 `DRW-0013` rev2 候选（`codist/drawing@7`，M3，PRD-0001 rev33，ARCH-0001 rev19）。",
        ),
        (
            "> 本图是“候选图纸”，不是实现：`evaluate` 与八个测试文件要等 B5 才落盘，所以在 B5 之前\n> `check --stage list` 只会剩 8 条 `E_AC_UNREACHABLE`；这不是图纸缺陷，也不放宽 strict。",
            "> 本图是“候选图纸”，不是实现；B5 之后 `evaluate` 与八个测试文件已落盘，rev2 的 29 步\n> 按当前实现复跑（见 `dispatch/DRW-0013/dry-run.md` 的 `## rev2 干跑`），不放宽 strict。",
        ),
        (
            "- **REQ-79 架构契合**：REQ 文本里显式引用的模块/层/码在 ARCH rev3 与码表里不存在时给 warning",
            "- **REQ-79 架构契合**：REQ 文本里显式引用的模块/层/码在 ARCH rev19 与码表里不存在时给 warning",
        ),
        (
            "- **报告路径**：`codist.evaluate`（EP-03/04/05/06）只输出确定性 JSON 与 `review.pending[]`，\n"
            "  不写产物、不改账本；**有差距仍退 0**（它不是门禁，REQ-68）。它只在**输入坏**时退 2：\n"
            "  评审记录缺段/不可解析、图纸不可解析、或产物根缺必需输入。EP-04/05/06 的 negative 同时\n"
            "  证明“validator 会拒绝坏记录”与“报告路径真的走到了三个包装函数”；注册被拒的证据是\n"
            "  AC-97/98/99/100 的测试直接调 `prd_revision.review_gate`。两条路径同一批 validator，不许分叉。",
            "- **报告路径**：`codist.evaluate`（EP-03/04/05/06）只输出确定性 JSON 与 `review.pending[]`，\n"
            "  不写产物、不改账本；**有差距仍退 0**（它不是门禁，REQ-68）。它只在**输入坏**时退 2：\n"
            "  评审记录缺段/不可解析、图纸不可解析、产物根缺必需输入，或记录声明的能力/产物与真实图纸\n"
            "  对不上（这是记录与产物集不一致，不是“机器判不了”的待评审项）。可报告差距（没有记录时的原子性\n"
            "  候选与近重复、合法记录里的 new_req/merge 待兑现）进 `review.pending[]` 并退 0；提供的记录\n"
            "  缺结论、差异处置不合法则按输入坏退 2（W-08/W-09/W-15 的 CLI 负例就是这两种退出码）。\n"
            "  T03/C-01 用重复 REQ 直接证明“pending 非空而退出 0”。EP-04/05/06 的 negative 同时证明\n"
            "  “validator 会拒绝坏记录”与“报告路径真的走到了三个包装函数”；注册被拒的证据是\n"
            "  AC-97/98/99/100 的测试直接调 `prd_revision.review_gate`。两条路径同一批 validator，不许分叉。",
        ),
    ]
    for old, new in replacements:
        if old not in text:
            raise SystemExit(f"prose anchor not found: {old[:50]!r}")
        text = text.replace(old, new)
    TARGET.write_text(text, encoding="utf-8", newline="\n")

    # 回填 confirmation：drawing_hash 不覆盖 confirmation，先算后写。
    doc, findings = read_document(TARGET)
    if doc is None or findings:
        raise SystemExit(f"written block does not parse: {findings}")
    digest = drawing_hash(doc)
    at = datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()
    doc["confirmation"] = {
        "by": "supervisor",
        "at": at,
        "capability_ref": CAPABILITY_REF,
        "drawing_hash": digest,
    }
    body = dump(doc)
    text = TARGET.read_text(encoding="utf-8")
    start = text.index(MARKER) + len(MARKER)
    end = text.index("\n```", start)
    text = text[:start] + body.rstrip("\n") + text[end:]
    TARGET.write_text(text, encoding="utf-8", newline="\n")
    print(f"drawing_hash={digest}")
    print(f"at={at}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
