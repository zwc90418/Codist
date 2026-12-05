"""Build drawings/DRW-0020.md (rev1, codist/drawing@7).

单一入口：本脚本持有机器块与正文，重复运行得到逐字节相同的输出（除 confirmation.at）。
只写 drawings/DRW-0020.md；不碰 prd/ arch/ ledger/ reviews/ src/ tests/ docs/。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(".")
OUT = ROOT / "drawings" / "DRW-0020.md"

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
CONFIRMATION = {
    "by": "supervisor",
    "at": "2026-11-16T02:50:00+08:00",
    "capability_ref": (
        "operator@2026-11-15T23:40+08:00:夜间的这一轮授权（原文要点：签各类文档包括 PRD；"
        "签图纸/里程碑/架构；按最优方式代决）——DRW-0020 rev1 由督导代签"
    ),
    "drawing_hash": "89312655a8ec83e87ac7ca6f78237b317adc780155d8a91daafcf444c7d0c5dc",
}

LAYERS = [
    {"id": "domain", "may_depend_on": [], "must_not_depend_on": ["service", "io", "cli"]},
    {"id": "service", "may_depend_on": ["domain", "io"], "must_not_depend_on": ["cli"]},
    {"id": "io", "may_depend_on": ["domain"], "must_not_depend_on": ["service", "cli"]},
    {"id": "cli", "may_depend_on": ["service", "domain", "io"], "must_not_depend_on": []},
]

MODULES = [
    {
        "id": "worker_config",
        "layer": "io",
        "path_prefix": "src/codist/worker_config.py",
        "responsibility": (
            "四类 worker 的类型→{artifact_kind, 写权} 映射表与 worker/<type>.md 的加载口径；"
            "映射表、worker/ 配置目录与 skill 描述三者漂移的判定（REQ-140/REQ-147 的单一权威）"
        ),
        "change_reason": "M7/REQ-140、REQ-147：类型闭集、写权边界与类型 md 注入没有代码，"
        "工具不知道一次派发是关于需求的还是关于施工的",
    },
    {
        "id": "worker_receipt",
        "layer": "domain",
        "path_prefix": "src/codist/worker_receipt.py",
        "responsibility": (
            "codist/worker-receipt@1 的字段闭集、缺字段与配置摘要一致性判定、排序稳定的确定性序列化"
        ),
        "change_reason": "M7/REQ-148：收据只是 report.md + gates.log 的约定，机器判不了“这份提交完整吗”",
    },
    {
        "id": "worker_runtime",
        "layer": "service",
        "path_prefix": "src/codist/worker_runtime.py",
        "responsibility": (
            "三轴校验（stage 只校验不判断）、一次派发一个制品、dispatch 三事件生命周期与单轮预算、"
            "worker 权限边界（可发事件集合）与自评审边界"
        ),
        "change_reason": "M7/REQ-141、REQ-146、REQ-149、REQ-151：派发没有阶段与身份维度，"
        "预算没有锚点，worker 能发什么事件没有细分",
    },
]

FORBIDDEN_EDGES = [
    {"from": "domain", "to": "service", "reason": "纯判定层不得编排服务层"},
    {"from": "domain", "to": "cli", "reason": "纯判定层不得依赖入口"},
    {"from": "service", "to": "cli", "reason": "服务层不得依赖入口"},
    {"from": "io", "to": "service", "reason": "io 层不得反向编排服务层"},
    {"from": "io", "to": "cli", "reason": "io 层不得依赖入口"},
]

EPISODES = [
    ("EP-01", "T01", "Types"),
    ("EP-02", "T01", "PromptDocs"),
    ("EP-03", "T02", "Stage"),
    ("EP-04", "T03", "Budget"),
    ("EP-05", "T04", "Receipt"),
    ("EP-06", "T05", "Authority"),
    ("EP-07", "T05", "SelfReview"),
]

ENTRYPOINTS = []
for ep_id, creator, case_class in EPISODES:
    cmd = "{python} -m unittest tests.test_worker_contract." + case_class
    ENTRYPOINTS.append({
        "id": ep_id,
        "kind": "api",
        "created_by": creator,
        "invoke": cmd,
        "auth": "none",
        "limits": {"timeout_s": 120},
        "e2e": {"cmd": cmd, "expect_exit": 0},
    })

#: (wiring id, EP, to-symbol, negative cmd, negative_case, error_code)
#:
#: 负例的分工（见正文 §4.4）：AC 指定的业务码（`BLOCK_ROUTE_MISMATCH` /
#: `E_DISPATCH_NO_STAGE` / `E_DISPATCH_MULTI_ARTIFACT` / `E_WORKER_TYPE_UNKNOWN` /
#: `E_WORKER_KIND_MISMATCH`）保持不变，由对应类的 **case 方法**断言；但它们的名字**没有**
#: 登记进 `code_registry.KNOWN_REJECT_CODES`，不能当 `negative.error_code`（会报
#: `E_WIRING_NEGATIVE_CODE_UNKNOWN`）。所以每条 wiring 另配一条**形状错误**负例，绑定同一条边
#: 真实返回、且已登记的拒绝码——不替换、不降级 AC 的业务码。
WIRES = [
    (
        "W-01", "EP-01", "worker_config#type_map",
        "{python} -m unittest tests.test_worker_contract.Types.test_worker_type_not_string_rejected",
        "形状负例：`worker_type` 不是字符串 → E_TYPE_MISMATCH；AC-165/c1 的**业务**负例是"
        "“字符串但不在闭集”，由 Types.test_c1 断言 E_WORKER_TYPE_UNKNOWN（两条输入不同、两条断言各自独立）",
        "E_TYPE_MISMATCH",
    ),
    (
        "W-02", "EP-01", "worker_config#write_authority",
        "{python} -m unittest tests.test_worker_contract.Types.test_artifact_kind_not_string_rejected",
        "形状负例：`artifact_kind` 不是字符串 → E_TYPE_MISMATCH；AC-165/c2 的**业务**负例是"
        "“两个都合法但互不匹配”，由 Types.test_c2 断言 E_WORKER_KIND_MISMATCH",
        "E_TYPE_MISMATCH",
    ),
    (
        "W-03", "EP-01", "worker_config#skill_drift",
        "{python} -m unittest tests.test_worker_contract.Types.test_skill_drift_reported",
        "映射表、worker/ 配置目录与 skill 描述三者不一致时 doctor 必须报漂移："
        "这条本来就用已登记的 E_DOCTOR_MISSING，没有业务码缺口",
        "E_DOCTOR_MISSING",
    ),
    (
        "W-04", "EP-02", "worker_config#load_type_md",
        "{python} -m unittest tests.test_worker_contract.PromptDocs.test_md_hash_binding_tampered",
        "负例打的是**本次派发自己**的 md 哈希绑定：requested.worker_md.sha256 与它内联的 md 字节不符"
        "（值是错的），走已登记的 E_FIELD_OUT_OF_RANGE；**不**拿当前 md 去裁决历史派发——"
        "md 改一行不追溯由 PromptDocs.test_c2 断言（AC-172/c2）",
        "E_FIELD_OUT_OF_RANGE",
    ),
    (
        "W-05", "EP-03", "worker_runtime#check_axes",
        "{python} -m unittest tests.test_worker_contract.Stage.test_stage_not_string_rejected",
        "形状负例：stage 不是字符串 → E_TYPE_MISMATCH；AC-166/c1 的**业务**负例是"
        "“合法的 stage 但与 next 不符”，由 Stage.test_c1 断言 BLOCK_ROUTE_MISMATCH 且不写 started",
        "E_TYPE_MISMATCH",
    ),
    (
        "W-06", "EP-03", "worker_runtime#require_stage",
        "{python} -m unittest tests.test_worker_contract.Stage.test_stage_out_of_closed_set_rejected",
        "形状负例：stage 在闭集之外（值错、不是缺字段）→ E_FIELD_OUT_OF_RANGE；"
        "AC-166/c2 的**业务**负例是“缺整个 stage 键”，由 Stage.test_c2 断言 E_DISPATCH_NO_STAGE",
        "E_FIELD_OUT_OF_RANGE",
    ),
    (
        "W-07", "EP-03", "worker_runtime#single_artifact",
        "{python} -m unittest tests.test_worker_contract.Stage.test_artifacts_not_list_rejected",
        "形状负例：`artifacts` 不是列表 → E_TYPE_MISMATCH；AC-166/c3 的**业务**负例是"
        "“合法列表里放两个制品”，由 Stage.test_c3 断言 E_DISPATCH_MULTI_ARTIFACT",
        "E_TYPE_MISMATCH",
    ),
    (
        "W-08", "EP-04", "worker_runtime#dispatch_events",
        "{python} -m unittest tests.test_worker_contract.Budget.test_ended_payload_missing_key_rejected",
        "形状负例：ended 的 payload 缺必填键 → E_FIELD_MISSING；"
        "AC-171/c1 的**业务**负例是“同一 dispatch_id 根本没有 started”，独立输入、独立断言",
        "E_FIELD_MISSING",
    ),
    (
        "W-09", "EP-04", "worker_runtime#round_budget",
        "{python} -m unittest tests.test_worker_contract.Budget.test_timeout_outcome_out_of_set",
        "形状负例：超时的 ended 带闭集外的 outcome 值 → E_FIELD_OUT_OF_RANGE；"
        "AC-171/c2 的**业务**断言是“合法输入下 outcome=timeout 且该轮耗尽”，由 Budget.test_c2 断言",
        "E_FIELD_OUT_OF_RANGE",
    ),
    (
        "W-10", "EP-05", "worker_receipt#check_receipt",
        "{python} -m unittest tests.test_worker_contract.Receipt.test_receipt_unknown_key_rejected",
        "收据里出现字段闭集外的键，走已登记的 E_FIELD_UNKNOWN；"
        "AC-173/c1 的“缺字段被拒并列出缺的键”由 Receipt.test_c1 断言",
        "E_FIELD_UNKNOWN",
    ),
    (
        "W-11", "EP-05", "worker_receipt#serialize",
        "{python} -m unittest tests.test_worker_contract.Receipt.test_config_digest_not_string_rejected",
        "形状负例：`config_digest` **不是字符串** → E_TYPE_MISMATCH；"
        "AC-173/c2 的**业务**负例是“两边都是合法字符串但互不相等”，由 Receipt.test_c2 独立断言；"
        "序列化逐字节稳定由 Receipt.test_c3 断言（AC-173/c3）",
        "E_TYPE_MISMATCH",
    ),
    (
        "W-15", "EP-05", "worker_receipt#require_receipt_for_submit",
        "{python} -m unittest tests.test_worker_contract.Receipt.test_c4",
        "提交请求不带收据（或收据与 requested 不符）：`require_receipt_for_submit` 返回拒绝，"
        "拒绝码 E_FIELD_MISSING（缺必填的收据）；合法收据放行由同一条 case 的另一半断言，"
        "提交入口是否调用它由 DRW-0021 的 Submit 验收（§5.3）",
        "E_FIELD_MISSING",
    ),
    (
        "W-12", "EP-06", "worker_runtime#worker_events",
        "{python} -m unittest tests.test_worker_contract.Authority.test_worker_register_event_denied",
        "worker 发 prd.registered：账本的 E_CAPABILITY 就是这条拒绝码，负例直接绑它；"
        "AC-174/c1 的三类越权事件（含 drawing.amended / review.waived）由 Authority.test_c1 断言",
        "E_CAPABILITY",
    ),
    (
        "W-13", "EP-06", "worker_runtime#require_role",
        "{python} -m unittest tests.test_worker_contract.Authority.test_non_current_task_rejected",
        "代码 worker 挑非 current 任务：target 不在 current 集合，走已登记的 E_FIELD_OUT_OF_RANGE；"
        "AC-174/c2 由 Authority.test_c2 断言",
        "E_FIELD_OUT_OF_RANGE",
    ),
    (
        "W-14", "EP-07", "worker_runtime#self_review_scope",
        "{python} -m unittest tests.test_worker_contract.SelfReview.test_worker_waive_denied",
        "worker 发 review.waived：账本拒绝码 E_CAPABILITY；AC-176/c4 的“督导可发”由 "
        "SelfReview.test_c4 断言（AC-176/c4）",
        "E_CAPABILITY",
    ),
]

WIRING = []
_EP_CLASS = {ep_id: case_class for ep_id, _creator, case_class in EPISODES}
for wid, ep, symbol, neg_cmd, neg_case, code in WIRES:
    WIRING.append({
        "id": wid,
        "from": f"entrypoint:{ep}",
        "to": symbol,
        "negative_case": neg_case,
        "e2e": {
            "cmd": "{python} -m unittest tests.test_worker_contract." + _EP_CLASS[ep],
            "expect_exit": 0,
        },
        "negative": {"cmd": neg_cmd, "expect_exit": 0, "error_code": code},
    })

PREREQ = ["prd_registered(PRD-0001,33)", "milestone_confirmed(M7)"]


def run_run(run_id: str, cmd: str, exit_code: int = 0) -> dict:
    return {"id": run_id, "cmd": cmd, "expect_exit": exit_code}


def green(n: int, run_id: str, cmd: str, do: str, expect: str) -> dict:
    return {
        "n": n,
        "action": do,
        "run": run_run(run_id, cmd, 0),
        "do": do,
        "intent": "green",
        "expect": expect,
    }


def red(n: int, run_id: str, cmd: str, do: str, expect: str) -> dict:
    return {
        "n": n,
        "action": do,
        "run": run_run(run_id, cmd, 1),
        "do": do,
        "intent": "red",
        "expect": expect,
    }


def deliverable(did, kind, name, shape, req_refs, owner, reason) -> dict:
    return {
        "id": did,
        "kind": kind,
        "name": name,
        "shape": shape,
        "req_refs": req_refs,
        "infrastructure": {"owner": owner, "reason": reason},
    }


CONTRACT = "tests/test_worker_contract.py"

TASKS = []

# ---------------------------------------------------------------- T01
TASKS.append({
    "task_id": "T01",
    "title": "四类 worker 的类型闭集、{artifact_kind, 写权} 映射与类型 md 加载口径（REQ-140 / REQ-147）",
    "kind": "build",
    "depends_on": [],
    "order_reason": (
        "唯一无依赖任务：四类闭集与映射表是派发（T02）、预算（T03）、收据（T04）与权限（T05）的共同输入；"
        "类型 md 的加载与 sha256 回指又是收据 config 段的来源，所以与映射表同任务先定"
    ),
    "prerequisite": PREREQ,
    "steps": [
        red(
            1, "C-01", "{python} -m unittest tests.worker_config.type_map.probe",
            "先写红：类型闭集与 {artifact_kind, 写权} 映射表还没有可执行契约，探针断言未知类型必须被拒",
            "AssertionError: test_unknown_type_rejected 期待未知 worker_type 被 worker_config#type_map 拒，"
            "映射表尚未实现",
        ),
        green(
            2, "C-02", "{python} -m unittest tests.test_worker_contract.Types",
            "跑 Types 的 c1…c4：未知类型被拒、类型与制品不匹配被拒、四类各派一次且 requested 记三轴、"
            "三者漂移由 doctor 报出",
            "tests.test_worker_contract.Types 退出 0；c1 闭集外 worker_type 被拒并点名、"
            "c2 类型与制品不匹配被拒、c3 四类各派一次 dispatch.requested 同时记录 worker_type/artifact_kind/stage、"
            "c4 映射表与 worker/ 配置目录与 skill 描述不一致时 doctor 报漂移"
            "（AC-165/c1 AC-165/c2 AC-165/c3 AC-165/c4）",
        ),
        green(
            3, "C-03", "{python} -m unittest tests.test_worker_contract.PromptDocs",
            "跑 PromptDocs 的 c1…c4：有 md 时全文内联且 requested 记 sha256、改一行不追溯、"
            "与门禁矛盾的 md 不生效、无 md 记 none",
            "tests.test_worker_contract.PromptDocs 退出 0；c1 提示词含 md 全文且 dispatch.requested 有 worker_md.sha256、"
            "c2 md 改一行后**旧派发记录的哈希不变**（不追溯）、c3 md 与门禁矛盾时门禁仍拒、"
            "c4 无 md 时记录 none 且派发照常"
            "（AC-172/c1 AC-172/c2 AC-172/c3 AC-172/c4）",
        ),
    ],
    "done_when": {
        "evidence": ["C-01", "C-02", "C-03"],
        "fail": [
            "把四类写成一个可扩展的字符串枚举：c1 也拦得住未知值，但“扩类必须走 PRD 升版”变成注释，"
            "闭集就不再是闭集，其余绿都不算完成",
            "只判 worker_type 与 artifact_kind 是否在同一张表里，却不判写权：c2 全绿也证明不了"
            "“需求 worker 拿不到图纸写权”，不算完成",
            "doctor 漂移判定只看配置目录是否存在：三者（映射表/目录/skill 描述）任一处改了却没报漂移时，"
            "c4 绿也只是文件存在性检查，不算完成",
            "把类型 md 的哈希记在收据里而不是 dispatch.requested：收据能回指，但派发记录读不出发的是哪一版 md，"
            "不算完成",
            "把 md 的优先级读成“md 覆盖硬约束”：c3 让 md 生效一次就等于把门禁让给了文档，不算完成",
            "拿当前 md 的哈希去重算历史派发的校验：md 改一行就让旧派发变红，等于追溯（AC-172/c2 反过来要求不追溯）",
            "doctor 漂移只在 worker_config 内部判、不接到 doctor 的检查面上：c4 用直接调用私有函数凑绿，"
            "`{python} -m codist.doctor --skills` 仍然看不到这条项，不算完成",
        ],
    },
    "expected": [
        {
            "id": "X-01",
            "kind": "machine",
            "run": "C-02",
            "assert": "未知 worker_type 与非匹配 artifact_kind 各自被拒并点名；四类各派一次后 requested 三轴同在；"
            "映射表/配置目录/skill 描述三者不一致时 doctor 报漂移，一致时不报",
        },
        {
            "id": "X-02",
            "kind": "machine",
            "run": "C-03",
            "assert": "有 md：提示词含全文且 requested 的 worker_md.sha256 等于 md 字节摘要；md 改一行后旧派发的哈希不变；"
            "md 与门禁矛盾时门禁仍拒；无 md：worker_md 为 null 且派发照常",
        },
    ],
    "must_not": [
        "不得把四类做成开放枚举或插件：扩类必须走 PRD 升版，工具不得默认放行未登记类型",
        "不得只判类型名不判写权：类型与制品不匹配必须在入口被拒",
        "不得让 worker/ 配置目录或 skill 描述漂移降级成 warning",
        "不得把 md 的哈希只记在收据里而漏掉 dispatch.requested，也不得让 md 覆盖硬约束与门禁",
        "不得依赖 worker 自觉去读 worker/<type>.md：有则整段内联，没有则记 none",
    ],
    "deliverables": [
        deliverable(
            "D-01", "artifact", "src/codist/worker_config.py",
            "type_map：四类闭集 → {artifact_kind, 写权} 映射表（唯一权威）；write_authority：按类型与制品判写权；"
            "load_type_md：worker/<type>.md 的加载与整段内联，返回 sha256 或 null；"
            "skill_drift：映射表、worker/ 配置目录与 skill 描述三者逐项比对，返回漂移清单",
            ["REQ-140", "REQ-147"], "worker_config",
            "T01 的源码交付物归模块 worker_config；本图只登记归宿，产物消费关系由 ARCH 与实现承担",
        ),
        deliverable(
            "D-02", "artifact", CONTRACT,
            "Types：c1…c4 四条 case（业务码点名）+ 三条形状负例（test_worker_type_not_string_rejected / "
            "test_artifact_kind_not_string_rejected / test_skill_drift_reported，与 W-01…W-03 逐字一致）；"
            "c4 经 doctor 检查表验证接线。PromptDocs：c1…c4 + test_md_hash_binding_tampered 形状负例",
            ["REQ-140", "REQ-147"], "T01",
            "T01 的测试/夹具/收据交付物归该任务；本图不声明 produces/consumes 图",
        ),
        deliverable(
            "D-03", "artifact", "tests/fixtures/worker/config/",
            "四类映射的合法夹具（映射表 + worker/<type>.md + skill 描述三者一致），"
            "以及三种漂移反例（映射表多一类、配置目录缺一片、skill 描述少一条）",
            ["REQ-140", "REQ-147"], "T01",
            "T01 的测试/夹具/收据交付物归该任务；本图不声明 produces/consumes 图",
        ),
        deliverable(
            "D-04", "artifact", "worker/code.md",
            "代码 worker 的类型 md 示例：写权边界（只改已激活图纸 current 任务内代码）、"
            "三件事（干活 / propose / note）与“不自裁、不选通道、不改报告”的硬约束；"
            "它是 REQ-147 的加载样本，也是 REQ-149 的书面约束投影",
            ["REQ-147"], "T01",
            "T01 的测试/夹具/收据交付物归该任务；本图不声明 produces/consumes 图",
        ),
        deliverable(
            "D-05", "artifact", "src/codist/ledger_shapes.py",
            "跨图改动①（§5.2 第 1 行）：`dispatch.requested` 新增**可选**字段 `worker_type` / `artifact_kind` / "
            "`stage` / `worker_md{sha256}|null` / `config_digest`，旧两事件记录仍按原形状严格解析；"
            "文件属主是 DRW-0016/T03，本图只加这几个可选键、不改必填面与信封 v",
            ["REQ-140", "REQ-147"], "T01",
            "T01 的跨图交付物：文件属主是 DRW-0016/T03（handover 已指名 ledger_core），"
            "本图按 §5.2 施工并留前后 sha256",
        ),
        deliverable(
            "D-06", "artifact", "src/codist/doctor.py",
            "跨图改动⑤（§5.2 第 5 行）：把 worker_config#skill_drift 的三者比对接进 doctor 的检查清单，"
            "输出仍走 E_DOCTOR_MISSING；模块属主仍是 DRW-0019/T03，本图只加这一条接线、不改 doctor 的其他检查",
            ["REQ-140"], "T01",
            "T01 的跨图交付物：文件属主是 DRW-0019/T03（handover 已指名），本图按 §5.2 施工并留前后 sha256",
        ),
        deliverable(
            "D-07", "receipt", "dispatch/DRW-0020/T01/receipt.md",
            "逐条命令与退出码、四类映射表全文、三类漂移的判定路径与点名位置、md 哈希的前后对照、"
            "`ledger_shapes.py` 与 `doctor.py` 改动前后的 sha256",
            ["REQ-140", "REQ-147"], "T01",
            "T01 的测试/夹具/收据交付物归该任务；本图不声明 produces/consumes 图",
        ),
    ],
    "traces": {
        "prd": PRD,
        "req_refs": ["REQ-140", "REQ-147"],
        "ac_refs": ["AC-165", "AC-172"],
    },
    "touches": ["config", "contract", "errors"],
    "declarations": {
        "authority_of": [
            "worker_config#type_map",
            "worker_config#write_authority",
            "worker_config#load_type_md",
            "worker_config#skill_drift",
        ],
        "created": [
            {"path": CONTRACT, "reason": "M7 worker 运行时九类契约的回归骨架（本图七个 REQ 共用这一个文件）"},
            {"path": "tests/fixtures/worker/", "reason": "映射/派发/预算/收据/权限五组夹具"},
            {"path": "tests/worker_config/", "reason": "T01 的类型映射红探针"},
            {"path": "worker/code.md", "reason": "代码 worker 的类型 md 加载样本"},
        ],
        "config": [
            {
                "name": "worker/<type>.md（类型 md，可选）",
                "source": "仓库根 worker/<type>.md；不存在即视为 none",
                "default": "null（dispatch.requested.worker_md 记 null，不报错）",
                "runtime": "派发时读取并整段内联进提示词；sha256 写进 dispatch.requested 并由收据回指",
            },
            {
                "name": "四类闭集与写权映射表",
                "source": "src/codist/worker_config.py 的常量表（唯一权威）",
                "default": "无默认：缺表即启动失败，不降级成空集合",
                "runtime": "只读常量 + 与 worker/ 目录、skill 描述三者比对",
            },
        ],
        "contracts": [
            {
                "name": "codist/worker-config@1",
                "version": "@1",
                "breaking": "否：扩类必须走 PRD 升版；字段只增不改，旧类型映射不变",
            },
        ],
        "determinism": {
            "sort_keys": True,
            "clock": "不读墙钟：md 哈希只由字节决定，映射表是常量闭集",
            "input_hash": "worker/<type>.md 的 sha256 与映射表的规范化序列化",
        },
        "error_taxonomy": ["business_reject", "input"],
    },
})

# ---------------------------------------------------------------- T02
TASKS.append({
    "task_id": "T02",
    "title": "三轴派发与 stage 来源：stage 只能由工具给，不符即 BLOCK_ROUTE_MISMATCH 且不写 started（REQ-141）",
    "kind": "build",
    "depends_on": ["T01"],
    "order_reason": (
        "三轴里的 artifact_kind 要用 T01 的映射表才判得出“这次派发对什么干”，"
        "写权也来自那张表；先有表再判轴，否则只能判字段是否为空"
    ),
    "prerequisite": PREREQ,
    "steps": [
        red(
            1, "C-01", "{python} -m unittest tests.worker_runtime.check_axes.probe",
            "先写红：三轴独立校验与“stage 由工具给”还没有落点，探针断言 stage 与 next 不符必须被挡且不写 started",
            "AssertionError: test_stage_mismatch_blocked 期待声明的 stage 与 codist.next 不符时被 "
            "worker_runtime#check_axes 拒绝，且账本没有 dispatch.started",
        ),
        green(
            2, "C-02", "{python} -m unittest tests.test_worker_contract.Stage",
            "跑 Stage 的 c1…c4 与三条形状负例：stage 与 next 不符被挡且无 started、缺 stage 被拒、"
            "一次两制品被拒、worker 没有自判阶段的落点；三轴进 `dispatch.parse_spec` 的派发记录；"
            "operator 直接发起被拒并留 capability.denied（`once` 的三事件接线归 T03，见 §5.2）",
            "tests.test_worker_contract.Stage 退出 0；c1 BLOCK_ROUTE_MISMATCH 且该 dispatch_id 没有 dispatch.started、"
            "c2 缺 stage 被拒（E_DISPATCH_NO_STAGE）、c3 一次派发两个制品被拒（E_DISPATCH_MULTI_ARTIFACT）、"
            "c4 派发记录之外没有任何可供 worker 写“我判断的阶段”的字段、"
            "另加：`dispatch.parse_spec` 读入的三轴原样进 `dispatch.requested`，operator 直接发起被拒并写 "
            "capability.denied（REQ-141 末句，不是 AC-166 的 case）；`once` 写 started/ended 与预算由 T03 验收"
            "（AC-166/c1 AC-166/c2 AC-166/c3 AC-166/c4）",
        ),
    ],
    "done_when": {
        "evidence": ["C-01", "C-02"],
        "fail": [
            "让 worker 在报告里“复述”自己判断的阶段并据此放行：c4 也能过，但 stage 的权威回到了 worker 手里，"
            "其余绿都不算完成",
            "stage 不符时把 dispatch.started 写下去再回滚（或先启动 runner 再判）：账本里留下 started，"
            "预算也已经开始计，不算完成",
            "把“一次派发一个制品”实现成 warning 或只取第一个制品：c3 绿也等于默许多制品共享一次预算与收据",
            "把三轴合成一根轴（worker_type 推出 artifact_kind 与 stage）：字段都在，正交性没了，不算完成",
            "只在 worker_runtime 内部判三轴、不接 `dispatch.parse_spec`：单元绿了，"
            "但真实派发记录里仍然没有三轴，不算完成",
        ],
    },
    "expected": [
        {
            "id": "X-01",
            "kind": "machine",
            "run": "C-02",
            "assert": "stage 与 codist.next 不符 → BLOCK_ROUTE_MISMATCH 且同 dispatch_id 无 dispatch.started、"
            "不启动 runner、不消耗预算；缺 stage → E_DISPATCH_NO_STAGE；两个制品 → E_DISPATCH_MULTI_ARTIFACT；"
            "三轴原样进 dispatch.requested；operator 直接发起被拒并写 capability.denied；"
            "（started/ended 与预算接线不在本任务，见 T03 的 Events）"
            "派发记录与 worker 可写字段里都没有“自判阶段”的落点",
        },
    ],
    "must_not": [
        "不得让 worker 自己判断或声明阶段（stage 只能来自 codist.next 或派发命令的必填参数），"
        "也不得只在 worker_runtime 内部判三轴而不接进真实派发入口（parse_spec / once）",
        "不得在 stage 不符或三轴缺项时写 dispatch.started、启动 runner 或消耗单轮预算"
        "（dispatch.requested 是请求记录，可以留在账本里；被拒的是“开始干活”）",
        "不得允许一次派发带多个制品，也不得用 warning 代替拒绝",
        "不得把三根轴合成一根轴或互相推导",
        "不得让 operator 绕过督导直接发起派发：被拒动作本身要写 capability.denied",
    ],
    "deliverables": [
        deliverable(
            "D-01", "artifact", "src/codist/worker_runtime.py",
            "check_axes：三轴各自存在且互不推导，stage 与 codist.next 算出的阶段逐字比对，不符即 BLOCK_ROUTE_MISMATCH；"
            "require_stage：缺 stage 即拒（E_DISPATCH_NO_STAGE）；single_artifact：一次派发恰好一个制品"
            "（E_DISPATCH_MULTI_ARTIFACT）；require_initiator：dispatch.* 只允许督导发起，其余角色被拒并把 "
            "capability.denied 所需的 actor/事件/原因交给账本",
            ["REQ-141"], "worker_runtime",
            "T02 的源码交付物归模块 worker_runtime；本图只登记归宿，产物消费关系由 ARCH 与实现承担",
        ),
        deliverable(
            "D-02", "artifact", CONTRACT,
            "Stage 类（c1…c4）：四态各一条断言，断言对象是阻塞码、拒绝码、账本里有没有 dispatch.started "
            "与派发记录里有没有可写的 stage 字段",
            ["REQ-141"], "T02",
            "T02 的测试/夹具/收据交付物归该任务；本图不声明 produces/consumes 图",
        ),
        deliverable(
            "D-03", "artifact", "tests/fixtures/worker/dispatch/",
            "三轴夹具：合法三轴、缺 stage、两制品、stage 与 next 不符；另带一份 operator 直接发起的拒绝夹具"
            "（capability.denied 的输入）",
            ["REQ-141"], "T02",
            "T02 的测试/夹具/收据交付物归该任务；本图不声明 produces/consumes 图",
        ),
        deliverable(
            "D-04", "artifact", "src/codist/dispatch.py",
            "跨图改动③a（§5.2 第 3 行）：`parse_spec` 接受 worker_type / artifact_kind / stage 三轴并原样写进 "
            "dispatch.requested；发起者不是督导即拒并写 capability.denied。`once` 的三事件生命周期与预算"
            "接线**不在这里**（它要等 T03 的事件闭集与形状就位，见 §5.2 第 4 行与 T03/D-07）。"
            "模块属主仍是 DRW-0016/T12，本图只加这两处、不改既有 payload 语义",
            ["REQ-141"], "T02",
            "T02 的跨图交付物：文件属主是 DRW-0016/T12（handover 已指名 dispatch），本图按 §5.2 施工并留前后 sha256",
        ),
        deliverable(
            "D-05", "receipt", "dispatch/DRW-0020/T02/receipt.md",
            "逐条命令与退出码、四种派发输入的 stage 来源对照（工具给 vs 声明）、被挡时账本事件的前后计数、"
            "`src/codist/dispatch.py` 改动前后的 sha256",
            ["REQ-141"], "T02",
            "T02 的测试/夹具/收据交付物归该任务；本图不声明 produces/consumes 图",
        ),
    ],
    "traces": {"prd": PRD, "req_refs": ["REQ-141"], "ac_refs": ["AC-166"]},
    "touches": ["contract", "state", "errors"],
    "declarations": {
        "authority_of": [
            "worker_runtime#check_axes",
            "worker_runtime#require_stage",
            "worker_runtime#single_artifact",
        ],
        "created": [
            {"path": "tests/worker_runtime/", "reason": "T02/T03/T05 的三轴、预算、权限红探针"},
        ],
        "contracts": [
            {
                "name": "三轴派发契约 @1",
                "version": "@1",
                "breaking": "否：三轴只增字段不改语义；一次派发一个制品是门规则，不改 payload 形状",
            },
        ],
        "states": [
            {
                "from": "dispatch.requested（pending）",
                "to": "dispatch.started（running）",
                "authority": "worker_runtime#check_axes 与 worker_runtime#require_stage 两处判定通过后才写",
            },
            {
                "from": "dispatch.requested（pending）",
                "to": "dispatch.deferred（退避）",
                "authority": "探针全失败路径（REQ-145，归 DRW-0021）：不写 started、不计 attempts",
            },
            {
                "from": "dispatch.requested（pending）",
                "to": "dispatch.ended（settled）",
                "authority": "只对 rev32 之前的历史两事件记录回放，不追溯",
            },
        ],
        "error_taxonomy": ["business_reject", "input", "conflict"],
    },
})

# ---------------------------------------------------------------- T03
TASKS.append({
    "task_id": "T03",
    "title": "dispatch 三事件生命周期与三层预算：started 为锚点、无 started 的 ended 拒（REQ-146）",
    "kind": "build",
    "depends_on": ["T02"],
    "order_reason": (
        "预算的锚点是 dispatch.started，而 started 只在三轴校验与 stage 比对通过后才写；"
        "先有三轴门的落点，才谈得上“从哪一刻开始算一轮”"
    ),
    "prerequisite": PREREQ,
    "steps": [
        red(
            1, "C-01", "{python} -m unittest tests.worker_runtime.round_budget.probe",
            "先写红：单轮预算的窗口与“无 started 的 ended 拒”还没有落点，探针断言缺 started 的 ended 必须被拒",
            "AssertionError: test_ended_without_started_rejected 期待没有 dispatch.started 的 dispatch.ended "
            "被 worker_runtime#round_budget 拒，且不写任何预算消耗",
        ),
        green(
            2, "C-02", "{python} -m unittest tests.test_worker_contract.Events",
            "跑 Events（先于 Budget，因为预算要读真实事件）：三事件写进账本闭集、payload 形状可核、"
            "ended 的“必须有 started”在入口被拒、capability 表只允许督导发起 dispatch.*，"
            "并用**真实 `dispatch.once` + 假 runner + 注入时钟**证明 production 路径：runner 执行时 started 已落账、"
            "结束后同 dispatch_id 三事件齐、超时按预算落 timeout",
            "tests.test_worker_contract.Events 退出 0；dispatch.started / dispatch.deferred 被账本接受并可按 "
            "payload 形状复核；缺 started 的 ended 在入口被拒；非督导角色发 dispatch.* 被拒并写 capability.denied；"
            "真实 `dispatch.once` 走假 runner 时，runner 回调里读得到同 id 的 started、结束后 requested/started/ended "
            "三事件同 id 且耗时 = started.at → ended.at（假时钟）",
        ),
        green(
            3, "C-03", "{python} -m unittest tests.test_worker_contract.Budget",
            "跑 Budget 的 c1…c5：无 started 的 ended 拒、超时落 timeout 且预算耗尽、三轮各自独立、"
            "探针与排队不计入、历史两事件按 requested→ended 兼容",
            "tests.test_worker_contract.Budget 退出 0；c1 无 started 的 ended 被拒、"
            "c2 超时落 ended{outcome:timeout} 且该轮预算耗尽、c3 连续三次重试三轮预算各自独立、"
            "c4 探针 20 分钟与排队时长都不进单轮预算（假时钟）、"
            "c5 历史两事件记录按 requested→ended 回放且不补写 started"
            "（AC-171/c1 AC-171/c2 AC-171/c3 AC-171/c4 AC-171/c5）",
        ),
    ],
    "done_when": {
        "evidence": ["C-01", "C-02", "C-03"],
        "fail": [
            "把单轮预算算成 requested→ended：c2/c3 都能过，但排队与探针时间被计进预算，锚点错了，"
            "其余绿都不算完成",
            "让三层预算互相抵扣（重试次数吃掉单轮分钟数）：三轮总数对得上，但“互不抵扣”没了，不算完成",
            "给历史两事件记录补写一条 started 来“修好”它：c5 的兼容是靠追溯实现的，违反不追溯，不算完成",
            "超时只写 outcome 不标预算耗尽：c1…c4 全绿，但下一轮会拿剩余预算继续跑，不算完成",
            "Events 只接受“人工构造的事件”：闭集与形状都对了，但真实 `dispatch.once` 仍然先跑 runner 再补事件，"
            "C-02 的 production 断言必须真的走一次 once，不算完成",
        ],
    },
    "expected": [
        {
            "id": "X-01",
            "kind": "machine",
            "run": "C-02",
            "assert": "dispatch.started / dispatch.deferred 在账本事件闭集内且 payload 形状可核；"
            "缺 started 的 ended 在账本入口被拒（不只是服务层拒）；非督导角色发 dispatch.* 被拒并写 capability.denied；"
            "真实 once + 假 runner 下 runner 执行时 started 已落账、结束后三事件同 id、耗时 = started→ended",
        },
        {
            "id": "X-02",
            "kind": "machine",
            "run": "C-03",
            "assert": "同 dispatch_id 无 started 的 ended 被拒且不产生预算消耗；超时 → ended{outcome:timeout} 并耗尽该轮；"
            "三轮预算各自独立；requested→started 的排队与探针时长不入账；历史两事件记录回放不追溯、不补事件",
        },
    ],
    "must_not": [
        "不得把单轮预算的锚点放在 dispatch.requested 或 runner 启动时刻",
        "不得让三层预算（单轮 / 重试 / 变更）互相抵扣，也不得用重试预算替代单轮预算上限",
        "不得为历史两事件记录补写 dispatch.started，或按新口径重算它们的耗时",
        "不得在没有 started 的 ended 上写预算消耗字段",
        "不得读墙钟：预算窗口只由事件封套的 at 相减得出",
    ],
    "deliverables": [
        deliverable(
            "D-01", "artifact", "src/codist/worker_runtime.py",
            "dispatch_events：三事件（requested/started/ended）的顺序与前置校验，无 started 的 ended 一律拒，"
            "deferred 不写 started/ended；round_budget：单轮 = started.at → ended.at 的墙钟分钟、按 worker 类型取上限、"
            "排队与探针不计入、超时标记耗尽；历史两事件只回放不追溯",
            ["REQ-146"], "worker_runtime",
            "T03 的源码交付物归模块 worker_runtime；本图只登记归宿，产物消费关系由 ARCH 与实现承担",
        ),
        deliverable(
            "D-02", "artifact", CONTRACT,
            "Budget 类（c1…c5）：五态各一条断言，断言对象是拒绝码、ended 的 outcome、每轮耗时与事件条数，"
            "时间用注入的假时钟",
            ["REQ-146"], "T03",
            "T03 的测试/夹具/收据交付物归该任务；本图不声明 produces/consumes 图",
        ),
        deliverable(
            "D-03", "artifact", "tests/fixtures/worker/budget/",
            "事件序列夹具：三事件完整、缺 started、超时、连续三轮重试、rev32 之前的两事件历史记录；"
            "每条夹具只改一处，便于逐条归因",
            ["REQ-146"], "T03",
            "T03 的测试/夹具/收据交付物归该任务；本图不声明 produces/consumes 图",
        ),
        deliverable(
            "D-04", "artifact", "src/codist/ledger_core.py",
            "跨图改动②（§5.2 第 2 行）：事件闭集加入 dispatch.started / dispatch.deferred，"
            "ended 的“必须有 started”成为入口规则，capability 表的 dispatch.* 只允许督导；"
            "模块属主仍是 DRW-0016/T03，本图只加这三处、不改既有事件语义",
            ["REQ-146"], "T03",
            "T03 的跨图交付物：文件属主是 DRW-0016/T03（handover 已指名 ledger_core），本图按 §5.2 施工并留前后 sha256",
        ),
        deliverable(
            "D-05", "artifact", "src/codist/ledger_shapes.py",
            "跨图改动②的 payload 形状（与 T01 的 D-05、T03 的 D-07 同一批交付，分段）：dispatch.started / "
            "dispatch.deferred 的必填键与类型，以及 ended 新增可选 review / receipt 引用；"
            "requested 的可选字段已由 T01 落下，这里只追加，不重定义",
            ["REQ-146"], "T03",
            "T03 的跨图交付物：ledger_shapes 未在任何已注册图的 modules 里，本图按 §5.2 施工并留前后 sha256",
        ),
        deliverable(
            "D-07", "artifact", "src/codist/dispatch.py",
            "跨图改动③b（§5.2 第 4 行）：`once` 在**跑 runner 之前**写 dispatch.started、runner 结束后写 "
            "dispatch.ended 并接单轮预算（超时落 outcome=timeout、该轮耗尽）；缺 started 的 ended 在入口被拒。"
            "这一步排在 T03 的事件闭集与形状之后，因为两者都要先把 started/deferred 变成可写类型；"
            "模块属主仍是 DRW-0016/T12，本图只加这几处接线、不改既有 payload 语义",
            ["REQ-146"], "T03",
            "T03 的跨图交付物：文件属主是 DRW-0016/T12（handover 已指名 dispatch），本图按 §5.2 施工并留前后 sha256",
        ),
        deliverable(
            "D-06", "receipt", "dispatch/DRW-0020/T03/receipt.md",
            "逐条命令与退出码、每轮预算的 started/ended at 与分钟数、历史两事件回放的事件摘要（不新增事件）、"
            "`ledger_core.py` / `ledger_shapes.py` 改动前后的 sha256",
            ["REQ-146"], "T03",
            "T03 的测试/夹具/收据交付物归该任务；本图不声明 produces/consumes 图",
        ),
    ],
    "traces": {"prd": PRD, "req_refs": ["REQ-146"], "ac_refs": ["AC-171"]},
    "touches": ["persistence", "time", "state"],
    "declarations": {
        "authority_of": [
            "worker_runtime#dispatch_events",
            "worker_runtime#round_budget",
        ],
        "created": [
            {"path": "tests/fixtures/worker/budget/", "reason": "三事件与三层预算的事件序列夹具"},
        ],
        "time": {
            "clock": "注入：预算窗口只由事件封套 at 相减得出，测试用假时钟推进",
            "tz": "Asia/Shanghai",
            "snapshot": "started.at 与 ended.at 进收据 budget 段，两处必须与事件封套同值",
        },
        "idempotency": {
            "key": ["dispatch_id", "event.type"],
            "unique": ["同一 dispatch_id 至多一条 started", "同一 dispatch_id 至多一条 ended"],
            "transaction": "started 与 ended 各自 append 一条事件；deferred 不写 started/ended，也不计 attempts",
        },
        "states": [
            {
                "from": "dispatch.requested（pending）",
                "to": "dispatch.started（running）",
                "authority": "worker_runtime#check_axes 三轴与 stage 校验通过后写；先写 started 才算进入预算",
            },
            {
                "from": "dispatch.started（running）",
                "to": "dispatch.ended（settled）",
                "authority": "worker_runtime#dispatch_events：必须有同一 dispatch_id 的 started，否则拒",
            },
            {
                "from": "dispatch.started（running）",
                "to": "dispatch.ended{outcome:timeout}（预算耗尽）",
                "authority": "worker_runtime#round_budget：超过按类型配置的墙钟分钟即落 timeout",
            },
        ],
        "error_taxonomy": ["business_reject", "conflict", "input"],
    },
})

# ---------------------------------------------------------------- T04
TASKS.append({
    "task_id": "T04",
    "title": "收据契约 codist/worker-receipt@1：字段闭集、配置摘要一致、逐字节可复现（REQ-148）",
    "kind": "build",
    "depends_on": ["T03"],
    "order_reason": (
        "收据的 budget 段直接抄 T03 的 started/ended 事件 at，config 段抄 T01/T02 记下的组与 md 哈希；"
        "先有这两处事实，收据才有一致性可判"
    ),
    "prerequisite": PREREQ,
    "steps": [
        red(
            1, "C-01", "{python} -m unittest tests.worker_receipt.check_receipt.probe",
            "先写红：收据的字段闭集与缺字段拒绝还没有落点，探针断言缺 schema/at/by 的收据必须被拒并列键",
            "AssertionError: test_missing_fields_listed 期待缺字段的收据被 worker_receipt#check_receipt 拒，"
            "并逐键列出缺的键",
        ),
        green(
            2, "C-02", "{python} -m unittest tests.test_worker_contract.Receipt",
            "跑 Receipt 的 c1…c5：缺字段拒并列键、与 requested 配置摘要不一致拒、同输入两次序列化逐字节相同、"
            "**没有收据的提交请求被 `require_receipt_for_submit` 拒**、时间只取事件 at",
            "tests.test_worker_contract.Receipt 退出 0；c1 缺字段被拒并列出缺的键、"
            "c2 与 dispatch.requested 的 config_digest 不一致被拒、c3 同一输入两次序列化逐字节相同、"
            "c4 提交请求不带收据（或收据与 requested 不符）时 `worker_receipt#require_receipt_for_submit` 返回拒绝，"
            "带合法收据时放行；`Receipt.test_c4` 就是这条判定本身（不是“空值被 schema 拒”的替身）"
            "c5 收据里的时间字段与事件封套 at 逐字相同（不取墙钟）"
            "（AC-173/c1 AC-173/c2 AC-173/c3 AC-173/c4 AC-173/c5）",
        ),
    ],
    "done_when": {
        "evidence": ["C-01", "C-02"],
        "fail": [
            "只校验“字段在不在”不校验与 requested 的 config_digest：c1 能过，c2 也能过，"
            "但收据可以描述一次不存在的配置，不算完成",
            "用 dict 的插入顺序序列化：c3 同一进程内两次可能相同，换个构造顺序就不同，不算完成",
            "把 created_at 或 at 写成 datetime.now()：时间字段看起来有值，但与事件 at 不一致且不可复现，不算完成",
            "把 c4 写成“空字典被 schema 校验拒”就算通过：判定看起来绿了，但提交请求带一份错收据仍能过，"
            "那只是形状检查，不算完成",
        ],
    },
    "expected": [
        {
            "id": "X-01",
            "kind": "machine",
            "run": "C-02",
            "assert": "缺任一段 → 拒并逐键列出；config_digest 与 requested 不一致 → 拒；同输入两次 serialize 逐字节相同；"
            "无收据/坏收据 → `require_receipt_for_submit` 拒绝、合法收据放行；"
            "收据时间字段 = 事件封套 at",
        },
    ],
    "must_not": [
        "不得放宽字段闭集让未知键通过，也不得把缺字段降级成 warning",
        "不得让收据自己声明 config 段而不与 dispatch.requested 的 config_digest 核对",
        "不得在收据里写墙钟时间或让排序依赖 dict 插入顺序",
        "不得让“没有收据也能提交”成立：判定在 `require_receipt_for_submit`，提交入口（DRW-0021 的 submit）"
        "必须调它，绕过它即违例；也不得把收据与 report.md 混成同一份散文",
    ],
    "deliverables": [
        deliverable(
            "D-01", "artifact", "src/codist/worker_receipt.py",
            "check_receipt：字段闭集（schema/worker_type/artifact/stage/review/gates/propose/config/budget/at/by）、"
            "缺字段逐键列出、config_digest 与 dispatch.requested 一致性、review 三态（完整/not_applicable/pending）；"
            "require_receipt_for_submit：提交请求的收据判定（无收据/不符 → 拒、合法 → 放行），由 DRW-0021 的 submit 调用；"
            "serialize：键排序稳定、不含墙钟、同输入逐字节相同",
            ["REQ-148"], "worker_receipt",
            "T04 的源码交付物归模块 worker_receipt；本图只登记归宿，产物消费关系由 ARCH 与实现承担",
        ),
        deliverable(
            "D-02", "artifact", CONTRACT,
            "Receipt 类（c1…c5）：五态各一条断言，断言对象是拒绝码、缺键清单、两次序列化的字节相等、"
            "`require_receipt_for_submit` 的判放行/拒绝、时间字段与事件 at 相等；"
            "另带 test_receipt_unknown_key_rejected / test_config_digest_not_string_rejected 两条形状负例",
            ["REQ-148"], "T04",
            "T04 的测试/夹具/收据交付物归该任务；本图不声明 produces/consumes 图",
        ),
        deliverable(
            "D-03", "artifact", "tests/fixtures/worker/receipt/",
            "收据夹具：合法收据（review/pending/not_applicable 三态各一份）、缺字段收据、"
            "config_digest 不一致收据；每份都带对应的 dispatch.requested 夹具",
            ["REQ-148"], "T04",
            "T04 的测试/夹具/收据交付物归该任务；本图不声明 produces/consumes 图",
        ),
        deliverable(
            "D-04", "receipt", "dispatch/DRW-0020/T04/receipt.md",
            "逐条命令与退出码、合法收据全文、缺字段时的键清单、两次序列化的 sha256 对照",
            ["REQ-148"], "T04",
            "T04 的测试/夹具/收据交付物归该任务；本图不声明 produces/consumes 图",
        ),
    ],
    "traces": {"prd": PRD, "req_refs": ["REQ-148"], "ac_refs": ["AC-173"]},
    "touches": ["contract", "output", "typing"],
    "declarations": {
        "authority_of": [
            "worker_receipt#check_receipt",
            "worker_receipt#serialize",
            "worker_receipt#require_receipt_for_submit",
        ],
        "created": [
            {"path": "tests/worker_receipt/", "reason": "T04 的收据契约红探针"},
        ],
        "determinism": {
            "sort_keys": True,
            "clock": "不读墙钟：收据的 at 与 budget 段只从事件封套 at 抄",
            "input_hash": "config_digest 覆盖实际组 + 提示词哈希 + 类型 md 哈希，序列化前先规范化",
        },
        "contracts": [
            {
                "name": "codist/worker-receipt@1",
                "version": "@1",
                "breaking": "是（相对 report.md + gates.log 的散文约定）：收据首次成为机器契约，旧约定停用无过渡期",
            },
        ],
        "new_types": [
            {"name": "codist/worker-receipt@1", "kind": "contract"},
            {"name": "dispatch.ended.outcome=timeout", "kind": "enum_value"},
        ],
        "error_taxonomy": ["business_reject", "input"],
    },
})

# ---------------------------------------------------------------- T05
TASKS.append({
    "task_id": "T05",
    "title": "worker 权限边界与自评审边界：只做三件事、不改已注册制品与报告、不 waive（REQ-149 / REQ-151）",
    "kind": "build",
    "depends_on": ["T04"],
    "order_reason": (
        "权限判定要读收据与评审状态（“有没有报告、报告绑的是哪一版”），这两项事实由 T04 的收据契约固定；"
        "先能判收据完整，才判 worker 有没有越权动过报告"
    ),
    "prerequisite": PREREQ,
    "steps": [
        red(
            1, "C-01", "{python} -m unittest tests.worker_runtime.require_role.probe",
            "先写红：worker 可发事件集合与角色判定还没有落点，探针断言 worker 发 prd.registered 必须被拒并留痕",
            "AssertionError: test_role_violation_denied 期待 worker 发 prd.registered 被 worker_runtime#require_role "
            "拒，并写 capability.denied",
        ),
        green(
            2, "C-02", "{python} -m unittest tests.test_worker_contract.Authority",
            "跑 Authority 的 c1…c5：越权事件被拒并留痕、挑非 current 任务被拒、改报告字节被拒、"
            "四类可发事件表逐类列举且 doctor 无遗漏、工程管理 worker 改已注册图纸被拒；"
            "另加 REQ-149 的一句非 case 断言：worker 写 coverage 最终判定被拒（写锚点**候选**判定允许）",
            "tests.test_worker_contract.Authority 退出 0；c1 发 prd.registered / drawing.amended / review.waived 各自被拒"
            "并写 capability.denied、c2 挑非 current 任务被拒、c3 改评审报告字节被拒、"
            "c4 四类 worker 可发事件集合逐类列出且 doctor（复用 §5.2 第 5 行的接线）比对无遗漏、"
            "c5 工程管理 worker 写图纸草稿允许而改已注册图纸被拒；"
            "另加：worker 写 coverage 最终判定被 `require_role` 拒，写锚点候选判定允许"
            "（AC-174/c1 AC-174/c2 AC-174/c3 AC-174/c4 AC-174/c5）",
        ),
        green(
            3, "C-03", "{python} -m unittest tests.test_worker_contract.SelfReview",
            "跑 SelfReview 的 c1…c4：选组被拒、改报告字节被拒、报告与内容哈希绑定、worker 发 waived 被拒而督导可发",
            "tests.test_worker_contract.SelfReview 退出 0；c1 worker 选组被拒、c2 worker 改报告字节被拒、"
            "c3 只改 confirmation 不改内容时报告不 stale、c4 worker 发 review.waived 被拒而督导可发"
            "（AC-176/c1 AC-176/c2 AC-176/c3 AC-176/c4）",
        ),
    ],
    "done_when": {
        "evidence": ["C-01", "C-02", "C-03"],
        "fail": [
            "只按角色（worker/reviewer/supervisor）判而不按 worker 类型细分：c1 能过，"
            "但四类 worker 的可发事件集合仍是同一份，c4 的“逐类列举”无从判，不算完成",
            "越权动作只返回错误不写 capability.denied：c1 绿但没有留痕，违反 REQ-03，不算完成",
            "让 worker “请求”改通道被当成配置变更：c1 不涉及通道，c2 也绿，但自评审边界已被绕过，不算完成",
            "把“改报告字节”判成文件 mtime 变化：c3 能被绕过（同内容重写），报告与内容哈希的绑定没成立，不算完成",
        ],
    },
    "expected": [
        {
            "id": "X-01",
            "kind": "machine",
            "run": "C-02",
            "assert": "越权事件逐条被拒并写 capability.denied（actor = worker 类型）；非 current 任务被拒；"
            "改动评审报告字节被拒；四类 worker 的可发事件集合逐类可读且 doctor 比对无遗漏；"
            "工程管理 worker 的草稿写权与已注册图纸写权分开判",
        },
        {
            "id": "X-02",
            "kind": "machine",
            "run": "C-03",
            "assert": "worker 选组被拒；worker 改报告字节被拒；只改 confirmation 时报告不 stale；"
            "review.waived 由 worker 发起被拒、由督导发起通过",
        },
    ],
    "must_not": [
        "不得让 worker 自裁（自行判停/继续）、改图纸、挑任务、选通道、改评审报告或发 review.waived",
        "不得把越权拒绝只做成返回值而不写 capability.denied 留痕",
        "不得让 worker 自己挂 P2 债或自己写 owner 与到期（豁免只有督导能发）",
        "不得按角色一刀切而不按 worker 类型细分可发事件集合",
        "不得让“改报告字节”的判定依赖 mtime 或文件长度",
    ],
    "deliverables": [
        deliverable(
            "D-01", "artifact", "src/codist/worker_runtime.py",
            "worker_events：四类 worker 各自的可发事件集合（唯一表）；require_role：按类型 + 事件判允许，"
            "拒绝时返回 capability.denied 所需字段；self_review_scope：worker 只触发评审，选组/改报告/waive 由配置与督导决定",
            ["REQ-149", "REQ-151"], "worker_runtime",
            "T05 的源码交付物归模块 worker_runtime；本图只登记归宿，产物消费关系由 ARCH 与实现承担",
        ),
        deliverable(
            "D-02", "artifact", CONTRACT,
            "Authority 类（c1…c5）与 SelfReview 类（c1…c4）：断言对象是拒绝码、capability.denied 事件、"
            "current 任务判定、报告字节哈希与 stale 结论；另加 REQ-149 的非 case 断言"
            "（worker 写 coverage 最终判定被拒、写锚点候选判定允许）；"
            "并按 §4.4 为三条 wiring 各带一条形状负例（test_worker_register_event_denied / "
            "test_non_current_task_rejected / test_worker_waive_denied）",
            ["REQ-149", "REQ-151"], "T05",
            "T05 的测试/夹具/收据交付物归该任务；本图不声明 produces/consumes 图",
        ),
        deliverable(
            "D-03", "artifact", "tests/fixtures/worker/authority/",
            "四类 worker 的可发/不可发事件夹具（逐条）、越权事件的 capability.denied 期望形状、"
            "current 与非 current 任务各一份",
            ["REQ-149"], "T05",
            "T05 的测试/夹具/收据交付物归该任务；本图不声明 produces/consumes 图",
        ),
        deliverable(
            "D-04", "receipt", "dispatch/DRW-0020/T05/receipt.md",
            "逐条命令与退出码、四类 worker 可发事件表全文、越权拒绝的 capability.denied 事件样例、"
            "报告字节哈希前后对照",
            ["REQ-149", "REQ-151"], "T05",
            "T05 的测试/夹具/收据交付物归该任务；本图不声明 produces/consumes 图",
        ),
    ],
    "traces": {
        "prd": PRD,
        "req_refs": ["REQ-149", "REQ-151"],
        "ac_refs": ["AC-174", "AC-176"],
    },
    "touches": ["contract", "errors", "state"],
    "declarations": {
        "authority_of": [
            "worker_runtime#worker_events",
            "worker_runtime#require_role",
            "worker_runtime#self_review_scope",
        ],
        "created": [
            {"path": "tests/fixtures/worker/authority/", "reason": "四类 worker 的可发事件与越权夹具"},
        ],
        "contracts": [
            {
                "name": "worker 能力表（按类型细分）",
                "version": "REQ-03 既有表的新增分片",
                "breaking": "否：既有角色不变，只把 worker 一格按四类细分；未登记类型默认拒绝",
            },
        ],
        "states": [
            {
                "from": "worker 派发进行中",
                "to": "propose(repair|fix-only|continue)（申请）",
                "authority": "worker_runtime#require_role：worker 只能申请，不自裁",
            },
            {
                "from": "worker 派发进行中",
                "to": "note（只记录）",
                "authority": "worker_runtime#require_role：note 不改状态机",
            },
            {
                "from": "worker 派发进行中",
                "to": "capability.denied（越权被拒）",
                "authority": "worker_runtime#worker_events：注册/改图/改报告/waive/挑任务/选组一律拒绝并留痕",
            },
        ],
        "error_taxonomy": ["business_reject", "conflict"],
    },
})

# ---------------------------------------------------------------- T06
T06_STEPS = []
for idx, (ep_id, creator, case_class) in enumerate(EPISODES, start=1):
    cmd = "{python} -m unittest tests.test_worker_contract." + case_class
    if case_class == "Budget":
        expect = (
            f"{ep_id} 退出 0；三事件生命周期与三层预算全绿：c1 无 started 的 ended 拒、"
            "c2 超时落 timeout 且该轮耗尽、c3 三轮独立、c4 探针与排队不计入、c5 历史两事件只回放"
            "（AC-171/c1 AC-171/c2 AC-171/c3 AC-171/c4 AC-171/c5）"
        )
    else:
        expect = f"{ep_id} 退出 0；{case_class} 契约在集成轮里仍全绿"
    T06_STEPS.append(green(
        idx, f"C-0{idx}", cmd,
        f"从 {ep_id} 复跑 {case_class} 契约：入口 → 模块符号这条边在集成轮里仍然成立",
        expect,
    ))
T06_STEPS.append(green(
    8, "C-08",
    "{python} -m unittest tests.test_worker_contract.Types tests.test_worker_contract.PromptDocs "
    "tests.test_worker_contract.Stage tests.test_worker_contract.Budget "
    "tests.test_worker_contract.Events tests.test_worker_contract.Receipt "
    "tests.test_worker_contract.Authority tests.test_worker_contract.SelfReview",
    "同一轮复跑**本图的八个业务契约类**（不跑 DRW-0021 的六个类，也不跑 C-09 的 Docs）：四类映射、三轴、预算、事件闭集、收据、权限、自评审同时成立",
    "tests.test_worker_contract 的八个业务契约类退出 0；命令显式列出这八个类名，DRW-0021 以后加进来的类不会被这条命令带上",
))
T06_STEPS.append(green(
    9, "C-09", "{python} -m unittest tests.test_worker_contract.Docs",
    "跑 Docs：docs/WORKER.md 存在、七节标题齐全且每节都有可复跑命令；"
            "cross-drawing.md 的五行覆盖 §5.2 全部五项跨图改动；"
    "dispatch/DRW-0020/T06/cross-drawing.md 存在且 §5.2 的**五项**跨图改动各有属主、施工任务与验收命令",
    "tests.test_worker_contract.Docs 退出 0；docs/WORKER.md 的七个小节标题与七类契约一一对应、"
    "每节含一条 `{python}` 命令；cross-drawing.md 的 5 行分别指到 T01/T02/T03 的交付物与验收命令，"
            "第 5 行的 doctor 接线不能漏",
))

TASKS.append({
    "task_id": "T06",
    "title": "集成收口：八个业务类逐条复跑、五处跨图改动核对与 M7 worker 教学增量（交叉）",
    "kind": "integration",
    "depends_on": ["T01", "T02", "T03", "T04", "T05"],
    "order_reason": (
        "集成任务必须最后：它要复跑全部七个入口的 e2e 与八个契约类，并把 §5.2 五处跨图改动的"
        "验收结果收进一张清单；这些都以 T01–T05 的交付物存在为前提"
    ),
    "prerequisite": PREREQ,
    "steps": T06_STEPS,
    "done_when": {
        "evidence": ["C-01", "C-02", "C-03", "C-04", "C-05", "C-06", "C-07", "C-08", "C-09"],
        "fail": [
            "只跑整文件一条命令就算集成：七类契约都在里面，但 DRW-0021 的类也会被带上、"
            "“每个入口各自可达”没被逐条复跑，不算完成",
            "把 §5.2 的五处跨图改动留给“以后”：集成复跑全绿，但三事件写不进账本、doctor 不查漂移、"
            "三轴到不了真实派发入口，交付物与证据链不自洽，不算完成",
            "教学文档只复述 PRD 条文而不写“这一版怎么用”：C-09 的 Docs 类只查标题与命令，"
            "内容质量另由评审看，拿它冒充教学完成不算完成",
            "把本任务的复跑写成 T01–T05 的复制粘贴并共用 run.id：证据链无法区分“谁证明了什么”，不算完成",
        ],
    },
    "expected": [
        {
            "id": "X-01",
            "kind": "machine",
            "run": "C-08",
            "assert": "本图八个业务契约类在同一轮里同时全绿；命令显式列出类名，DRW-0021 后加的类不进入本轮，"
            "任一入口的接线断掉时本轮红，不存在“多数通过”的掩盖",
        },
        {
            "id": "X-02",
            "kind": "machine",
            "run": "C-09",
            "assert": "docs/WORKER.md 存在、七节标题齐全、每节含一条可复跑命令；"
            "cross-drawing.md 的五行为 §5.2 五项跨图改动各写属主、落点与验收命令",
        },
    ],
    "must_not": [
        "不得用整文件一条命令代替“八个业务类显式列出 + 每个入口逐条复跑 + Docs 单独跑”",
        "不得把 §5.2 的五处跨图改动写成“已随本图完成”而不跑对应验收命令",
        "不得为了让集成变绿而删掉任何一类契约或跳过某个入口",
        "不得让 C-09 的 Docs 类代替教学内容评审：它只查文档结构与命令在场",
        "不得改写已注册制品、图纸或评审报告；本任务只读它们，写权限于契约测试文件里**新增的 Docs 类**、"
        "自己的收据与教学文档，且不得改前五个任务已声明的断言",
    ],
    "deliverables": [
        deliverable(
            "D-01", "artifact", "docs/WORKER.md",
            "M7 worker 教学增量：四类 worker 与写权、三轴与 stage 来源、三事件与三层预算、类型 md 与优先级、"
            "收据契约、权限与自评审边界、跨图改动怎么验；七节各含一条可复跑命令与它证明的 AC case",
            ["REQ-146"], "T06",
            "T06 的教学/收据交付物归该任务；本图不声明 produces/consumes 图",
        ),
        deliverable(
            "D-02", "artifact", CONTRACT,
            "本任务在同一个契约文件里**新增 `Docs` 类**（文档结构与命令在场的检查：七节标题、每节一条 "
            "`{python}` 命令、cross-drawing.md 五行各有属主与验收命令），不改前五个任务已声明的断言；"
            "Docs 的实现与断言都归 T06，C-08 不跑它、C-09 只跑它",
            ["REQ-146"], "T06",
            "T06 的测试/夹具/收据交付物归该任务；本图不声明 produces/consumes 图",
        ),
        deliverable(
            "D-03", "artifact", "dispatch/DRW-0020/T06/cross-drawing.md",
            "§5.2 五项跨图改动的**验收结果**清单：每行写落点文件、原属主、本图施工任务、"
            "验收命令与实跑退出码、被改文件的前后 sha256；没有改动时写“只消费、未改”并附只读核对",
            ["REQ-146"], "T06",
            "T06 的教学/收据交付物归该任务；本图不声明 produces/consumes 图",
        ),
        deliverable(
            "D-04", "receipt", "dispatch/DRW-0020/T06/receipt.md",
            "逐条命令与退出码、七个入口的复跑顺序、八个业务类同轮复跑的汇总、Docs 类的核对结果",
            ["REQ-146"], "T06",
            "T06 的测试/夹具/收据交付物归该任务；本图不声明 produces/consumes 图",
        ),
    ],
    "traces": {"prd": PRD, "req_refs": ["REQ-146"], "ac_refs": ["AC-171"]},
    "touches": ["output", "contract", "time"],
    "declarations": {
        "created": [
            {"path": "docs/WORKER.md", "reason": "M7 worker 教学增量（本任务新建）"},
            {"path": "dispatch/DRW-0020/T06/", "reason": "集成收据与跨图施工项清单"},
        ],
        "determinism": {
            "sort_keys": True,
            "clock": "不读墙钟：复跑顺序按 T01→T05 与入口编号固定",
            "input_hash": "九类契约文件的 sha256 与八个业务类同轮复跑的退出码",
        },
        "contracts": [
            {
                "name": "九类契约的集成入口",
                "version": "@1",
                "breaking": "否：本任务在契约文件里新增 Docs 类与它的断言（不改 T01–T05 的既有断言），"
                "并按类名复跑八个业务类",
            },
        ],
        "time": {
            "clock": "不读墙钟：复跑顺序与收据时间都取自事件封套 at",
            "tz": "Asia/Shanghai",
            "snapshot": "复跑顺序与每条的退出码进 T06 收据，时间只记事件 at",
        },
        "error_taxonomy": ["business_reject"],
    },
})

BLOCK = {
    "schema": "codist/drawing@7",
    "drawing_id": "DRW-0020",
    "revision": 1,
    "milestone": "M7",
    "title": "M7 worker 运行时基础：类型映射 / 三轴 / 预算 / 收据 / 权限边界",
    "prd": PRD,
    "architecture": {
        "arch": ARCH,
        "layers": LAYERS,
        "modules": MODULES,
        "forbidden_edges": FORBIDDEN_EDGES,
        "ceilings": {"file_lines": 1200, "method_lines": 120, "type_members": 16},
        "entrypoints": ENTRYPOINTS,
        "wiring": WIRING,
    },
    "entry": "T01",
    "scope": {
        "req_refs": [
            "REQ-140", "REQ-141", "REQ-146", "REQ-147", "REQ-148", "REQ-149", "REQ-151",
        ],
        "ac_refs": [
            "AC-165", "AC-166", "AC-171", "AC-172", "AC-173", "AC-174", "AC-176",
        ],
    },
    "forbidden": [
        "prd/**", "arch/**", "drawings/**", "ledger/**", "reviews/**", "reqdiscuss/**",
    ],
    "handover": [
        {
            "module": "worker_config",
            "to_drawing": "DRW-0020",
            "to_task": "T01",
            "capability_ref": "dispatch/DRW-0020/prompt.md",
        },
        {
            "module": "worker_receipt",
            "to_drawing": "DRW-0020",
            "to_task": "T04",
            "capability_ref": "dispatch/DRW-0020/prompt.md",
        },
        {
            "module": "worker_runtime",
            "to_drawing": "DRW-0020",
            "to_task": "T02",
            "capability_ref": "dispatch/DRW-0020/prompt.md",
        },
    ],
    "tasks": TASKS,
    "confirmation": dict(CONFIRMATION),
}

TITLE = """# DRW-0020 M7 worker 运行时基础（rev1，codist/drawing@7）

> 本文件是 `DRW-0020` 的 **rev1**，机器块 `revision: 1`、`schema: codist/drawing@7`、`milestone: M7`。
> 钉 **PRD-0001 rev33**（`133accf1…`）与 **ARCH-0001 rev19**（`9377c816…`），两个值取自账本
> `prd.registered` 与 `arch.registered` 的注册产物，不凭记忆。
> **pin 在本轮中途换过一次，原因与证据写在 §2**：派工时的上游是 rev32/rev18，施工期间另一路把
> PRD 升到 rev33、ARCH 升到 rev19（`arch.registered` seq245），旧 pin 随即被 `E_ARCH_STALE` 判红。
> **本图是施工合同，不是交付收据**：它不声称任何一条 REQ 已实现，也不含实现代码；
> 真正的逐条执行与留痕在施工轮（每个任务的 `dispatch/DRW-0020/T0x/receipt.md`）。

## 1. 范围：7 条 REQ / 7 条 AC / 31 个 case

`scope.req_refs` = REQ-140 / REQ-141 / REQ-146 / REQ-147 / REQ-148 / REQ-149 / REQ-151（7 条，M7 的
worker 运行时基础）；`scope.ac_refs` = AC-165 / AC-166 / AC-171 / AC-172 / AC-173 / AC-174 / AC-176（7 条）。

**不认领的 6 条 M7 需求：REQ-142 / REQ-143 / REQ-144 / REQ-145 / REQ-150 / REQ-152 归 DRW-0021**
（生命周期与提交合同、提交门、干跑、agent 通道、激活、教学门，对应 AC-167/168/169/170/175/177）。
本图**不**顺手带上它们：一句话判据——本图只回答“一次派发凭什么成立、花多少、交什么、谁不许动什么”，
不回答“提交门怎么卡”“图纸怎么激活”“干跑怎么落盘”。跨图依赖写在 §5。

七条 AC 全是 `cases` 形态，共 31 个 case：

| AC | REQ | case 数 | 认领任务 |
|---|---|---|---|
| AC-165 | REQ-140 | 4（c1…c4） | T01 |
| AC-166 | REQ-141 | 4（c1…c4） | T02 |
| AC-171 | REQ-146 | 5（c1…c5） | T03（T06 复跑） |
| AC-172 | REQ-147 | 4（c1…c4） | T01 |
| AC-173 | REQ-148 | 5（c1…c5） | T04 |
| AC-174 | REQ-149 | 5（c1…c5） | T05 |
| AC-176 | REQ-151 | 4（c1…c4） | T05 |

## 2. pin：当前注册事实

| 上游 | 版本 | hash |
|---|---|---|
| PRD-0001 | rev33 | `133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5` |
| ARCH-0001 | rev19 | `9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d` |

**为什么不是派工时给的 rev32/rev18**：派工写的是 `PRD rev32 / ARCH rev18`，本图按它开工；施工期间
（`arch.registered` seq245，2026-11-16T02:41:56+08:00）另一路把 PRD 升到 **rev33**、ARCH 升到 **rev19**，
`check` 随即报 `E_ARCH_STALE`（“pin 不是最新已注册版本”）。换 pin 之前先核对了 scope 面：

- `prd/PRD-0001.rev32.json` 与 `rev33.json` 的 `requirements` / `acceptance` **逐条相同**
  （152 条 REQ、178 条 AC 一条不差；差异只有 `revision` 与 `confirmation` 两处）；
- ARCH rev19 的标题自述“只跟 PRD rev33 重钉；**组件、模块、层、ADR 与 rev18 逐字相同**”，
  本图的三个模块与四层在 rev19 里一字未动。

所以换 pin 不改变本图任何一条判据；它是**同内容换版本号**，不是口径变化。如果督导认为本图必须钉
rev32/rev18，那就是另一件事：需要先把 ARCH rev19 回滚，或由督导判定“旧 pin 可豁免”。

`arch/REGISTRY.json` 是旧投影（只到 rev3/rev4），**权威是账本 `arch.registered`**；
可用 `PYTHONPATH=src py -c "from codist import review_store; print(review_store.registered_content_hash('.','arch','ARCH-0001',19))"`
复核本表的 hash。`milestone: M7` 在 `docs/plan.milestones.json` 里存在（前置 M6 已 `milestone.closed`，seq241）。

## 3. 任务切分与依赖

| 任务 | kind | 认领 | 交付 |
|---|---|---|---|
| T01 | build | REQ-140、REQ-147 / AC-165、AC-172 | 四类映射表 + 写权 + 类型 md 加载 + 三者漂移 |
| T02 | build | REQ-141 / AC-166 | 三轴校验、stage 只来自工具、一次一个制品、派发发起角色 |
| T03 | build | REQ-146 / AC-171 | 三事件生命周期、单轮预算锚点、三层互不抵扣、历史两事件只回放 |
| T04 | build | REQ-148 / AC-173 | `codist/worker-receipt@1` 字段闭集、配置摘要一致、逐字节可复现 |
| T05 | build | REQ-149、REQ-151 / AC-174、AC-176 | 三件事边界、可发事件集合、自评审通道/报告只读 |
| T06 | integration | 交叉（traces 复跑 AC-171） | 八个业务类逐条复跑、五处跨图改动核对、`docs/WORKER.md` 教学 |

依赖：`T01 → T02 → T03 → T04 → T05 → T06`（线性，且 T06 直接依赖前五个）。
每一跳的理由都写在对应任务的 `order_reason` 里：映射表先于判轴（T01→T02），stage 门先于预算锚点（T02→T03），
预算事件先于收据的时间段（T03→T04），收据完整性先于“报告有没有被越权改过”（T04→T05），
前五个的交付物存在才谈得上集成复跑（T05→T06）。

**T06 的 AC-171 是复跑证据，不是第二条认领**：整条 AC 的认领人仍是 T03（`traces.ac_refs` 的
唯一执行属主）；T06 只把七个入口在同一轮里再跑一遍，`expect` 里点名 AC-171 的 c1…c5 是为了让
“集成轮真的跑了生命周期契约”可判。这与 DRW-0016 的 T06 挂 REQ-110/AC-134 是同一手法。

## 4. `@7` 判据在本图的落法

### 4.1 每步三件套与“真红”探针

T01–T05 各有一条 `intent=red` 的探针步骤，路径按 `tests/<模块>/<符号>/probe.py` 命名
（`tests.worker_config.type_map.probe`、`tests.worker_runtime.round_budget.probe`…）。
这不是花样：`E_STEP_INTENT` 要求 red 步的 `expect` 点名一条**真实调用边**，而 `_step_runs_edge`
对 wiring 节点只认“去注释后的命令里同时出现模块名与符号名”，所以探针路径必须把
`worker_runtime` 与 `round_budget` 都带成独立词。绿步的 `expect` 一律落到可定位 token
（`tests.test_worker_contract.<Class>`、`C-xx` 运行 id、`AC-xx/cN`），不写“通过/ok”这类空话。

### 4.2 交付物用 `infrastructure`，不用 `produces`（有理由，不是漏）

`@7` 的 `E_DELIVERABLE_INDEX` 允许两个出口：`produces{kind,ref}` 或 `infrastructure{owner,reason}`。
本图一律用后者，理由是**产物闭包在这个图里没有真实消费者**：

- `produces.kind` 的闭集是 `symbol / module / entrypoint / command / error_code / test`；
- 本图的三个模块都**不能有 CLI**：`worker_config` 是 io 层、`worker_receipt` 是 domain 层（ARCH §3
  禁止 domain/io 依赖 argparse），`worker_runtime` 是 service 层（同样不得含 CLI），所以没有任何步骤
  能写成 `{python} -m codist.worker_config …`——`module` 型产物拿不到“步骤派生”的消费者；
- 若硬给 `symbol` 型产物编一条 `consumes`，只是把 `E_ARTIFACT_UNUSED` 藏起来，制造假边；
- 三个入口的 `e2e` 是 unittest 目标，派生消费的键是 `test:tests.test_worker_contract.Types`，
  与 `produces.ref` 的路径键不同源，也对不上。

因此本图走 `infrastructure{owner,reason}`：`owner` 取本图任务 id 或已声明的模块 id，`reason` 写清
“本图只登记归宿，产物消费关系由 ARCH 与实现承担”。这不是豁免，是闭集允许的另一半出口。

### 4.3 `touches` 是触发器词，不是模块名

`E_TRIGGER_UNKNOWN` 的闭集是 `errors / persistence / time / config / state / output / typing /
contract / retire / concurrency`，明写“模块名不是触发器”。所以本图的 `touches` 写的是**这次改动
触发了哪一类风险**（T01 `config/contract/errors`、T03 `persistence/time/state`、T04 `contract/output/typing`…），
模块归属写在 `architecture.modules[]` 与 `declarations.authority_of` 里，两处不混用。

### 4.4 业务码与 `negative.error_code`：两条输入、两种码，谁也不替换谁

AC-166 在判据正文里点名了三个业务码：`BLOCK_ROUTE_MISMATCH`（c1）、`E_DISPATCH_NO_STAGE`（c2）、
`E_DISPATCH_MULTI_ARTIFACT`（c3）；AC-165 的 c1/c2 在讨论稿里对应 `E_WORKER_TYPE_UNKNOWN` /
`E_WORKER_KIND_MISMATCH`。**这些码一个都不改、不降级**：它们由 `Stage.test_c1/c2/c3` 与
`Types.test_c1/c2` 直接断言。

问题出在**另一面**：`code_registry` 明写 `BLOCKED_CODES` 不进 `KNOWN_REJECT_CODES`
（“`BLOCK_*` 是流程状态阻塞码，不是校验器返回的拒绝码”），而上面这几个 `E_*` 也还没有登记进
任何一张码表。于是 `E_WIRING_NEGATIVE_CODE_UNKNOWN` 会把它们挡在 `negative.error_code` 之外。

本图的处理是**给每条 wiring 另配一条形状错误负例**，而不是拿业务码换一个通用码。两条负例是
**两条不同的输入**，不是同一个输入要两个码：

| 边 | 业务负例（AC 的 case 方法） | 形状负例（wiring 的 `negative.cmd`） |
|---|---|---|
| `worker_config#type_map` | 字符串但不在闭集 → `E_WORKER_TYPE_UNKNOWN`（`Types.test_c1`） | `worker_type` 不是字符串 → `E_TYPE_MISMATCH` |
| `worker_config#write_authority` | 两个都合法但互不匹配 → `E_WORKER_KIND_MISMATCH`（`Types.test_c2`） | `artifact_kind` 不是字符串 → `E_TYPE_MISMATCH` |
| `worker_runtime#check_axes` | 合法 stage 但与 next 不符 → `BLOCK_ROUTE_MISMATCH` 且不写 started（`Stage.test_c1`） | stage 不是字符串 → `E_TYPE_MISMATCH` |
| `worker_runtime#require_stage` | 缺整个 stage 键 → `E_DISPATCH_NO_STAGE`（`Stage.test_c2`） | stage 在闭集之外 → `E_FIELD_OUT_OF_RANGE` |
| `worker_runtime#single_artifact` | 合法列表里放两个制品 → `E_DISPATCH_MULTI_ARTIFACT`（`Stage.test_c3`） | `artifacts` 不是列表 → `E_TYPE_MISMATCH` |
| `worker_runtime#dispatch_events` | 同一 dispatch_id 没有 started → 拒（`Budget.test_c1`） | ended 的 payload 缺必填键 → `E_FIELD_MISSING` |
| `worker_runtime#round_budget` | 合法输入下 outcome=timeout 且该轮耗尽（`Budget.test_c2`） | outcome 值不在闭集 → `E_FIELD_OUT_OF_RANGE` |
| `worker_receipt#check_receipt` | 缺必填字段并列出缺的键（`Receipt.test_c1`） | 收据出现闭集外的键 → `E_FIELD_UNKNOWN` |
| `worker_receipt#serialize` | 两边都是合法字符串但互不相等（`Receipt.test_c2`） | config_digest 不是字符串 → `E_TYPE_MISMATCH` |
| `worker_runtime#worker_events` / `#self_review_scope` | 越权事件 → `E_CAPABILITY`（账本原生拒绝码，AC 未另立业务码） | 同上（越权本身就是能力拒绝，没有第二个码） |
| `worker_config#skill_drift` | 三者漂移 → `E_DOCTOR_MISSING`（AC 未另立业务码） | 同上 |

两条负例各自有独立命令、独立断言；正文与测试都不出现“把 `E_DISPATCH_NO_STAGE` 改名成
`E_FIELD_MISSING`”这种替换。

**码表债（未证明事项，且不是“登记完就自动变合法”）**：`code_registry` 把 `flow_model.BLOCKED_CODES`
**排除在拒绝码之外是设计决定**（阻塞码不是校验器返回的码），所以“把 `BLOCK_ROUTE_MISMATCH` 登记进
`BLOCKED_CODES` 就能当 `negative.error_code`”**不成立**。要让阻塞码成为负例绑定值，必须先改
`code_registry` 的登记口径（一次经审批的 schema 变更，归专门的码表任务/M8），本图**不承诺**这件事、
也不把它写成“rev2 自动收紧”。本图留下的可复核事实只有一条：每条边都会拒绝一类坏输入，且它返回的
拒绝码已登记。M7 的 6 个业务码/阻塞码是否登记、以什么形式登记，owner=supervisor，到期=M7 收口前，
由那条改动决定本图 rev2 怎么写。

### 4.5 `confirmation` 没有 `reason` 字段

`@7` 的 `confirmation` 键闭集是 `{by, at, drawing_hash, capability_ref}`；多写一个 `reason` 会报
`E_FIELD_UNKNOWN`（实测：`/confirmation/reason`）。所以“本图范围一句话”写在这里与 §1，`capability_ref`
只写授权来源。签名由督导代签（`by=supervisor`），`at` 是本机真实时间带 `+08:00`。

### 4.6 case 点名与整图步骤并集

`E_AC_NOT_EXECUTED` 对 `cases` 型 AC 按**整图步骤并集**判（每个 case 只要有某条步骤真的会跑到它），
`E_AC_CASE_UNPROVEN` 则要求**认领它的任务**的某一步 `expect` 点名 `AC-xx/cN`。本图的做法：

- 每个 case 的验收命令是 `tests.test_worker_contract.<Class>.test_cN`，认领任务的绿步跑**类级目标**
  `tests.test_worker_contract.<Class>`——unittest 的类目标会真的跑掉它的全部用例，这不是字符串相似；
- `expect` 里逐条写 `AC-xx/c1 … AC-xx/cN`，一个不落；
- T06 不点名任何它没认领的 case（只点名 AC-171 的五个，因为它复跑 Budget）。

## 5. 跨图依赖与归属边界（写给施工轮与评审）

### 5.1 与 DRW-0021 的分界

| 面 | 本图 | DRW-0021 |
|---|---|---|
| 模块 | `worker_config` / `worker_receipt` / `worker_runtime` | `submit` / `activation` / `dry_run` / `channel_probe` / `teaching` |
| REQ | 140/141/146/147/148/149/151 | 142/143/144/145/150/152 |
| 事件 | `dispatch.requested/started/ended/deferred` 的生命周期与预算 | `dispatch.deferred` 的探针全失败路径与退避 fold、`drawing.activated` |
| 收据 | 形状、校验、可复现 | 收据里的 `review` 三态与提交门如何消费它 |

**模块集合不重叠**，所以两张图各自注册时不会互相触发 `E_OWNER_DUPLICATE`。**测试文件是同一个**
`tests/test_worker_contract.py`：本图声明 `Types / Stage / Budget / PromptDocs / Receipt / Authority /
SelfReview / Docs` 九类，DRW-0021 声明 `Lifecycle / Submit / DryRun / Channels / Activation / Teaching` 六类；
两边都不改对方的类（这是文件级共享，不是属主共享）。

### 5.2 五处跨图改动：本图施工、本图验收、不留“到时候再定”

这五处改动的文件**已有属主**，本图不把它们的模块 id 重新写进 `architecture.modules[]`
（重写就是给同一条能力立第二个属主）。但“属主不是本图”不等于“本图不用施工”，也不等于“等原图重开”：
**由本图的 T01/T02/T03 直接改**，每处都有交付物、验收命令与前后 `sha256`，且都排在消费它的绿步之前。
施工路径只有这一条；不走“由原图重开再改”的第二条路（那会把“谁施工”变成施工轮才能决定的事）。

| # | 改动 | 落点 | 原属主 | 施工任务 | 验收命令 |
|---|---|---|---|---|---|
| 1 | `dispatch.requested` 新增可选字段（`worker_type` / `artifact_kind` / `stage` / `worker_md` / `config_digest`） | `src/codist/ledger_shapes.py` | DRW-0016/T03 | **T01** | `{python} -m unittest tests.test_worker_contract.Types` |
| 2 | `dispatch.started` / `dispatch.deferred` 进事件闭集与 payload 形状、ended 的“必须有 started”、`dispatch.*` 只允许督导 | `src/codist/ledger_core.py`、`src/codist/ledger_shapes.py` | DRW-0016/T03 | **T03** | `{python} -m unittest tests.test_worker_contract.Events` |
| 3 | 三轴进出派发入口：`parse_spec` 接受三轴、发起者判定 | `src/codist/dispatch.py` | DRW-0016/T12 | **T02** | `{python} -m unittest tests.test_worker_contract.Stage` |
| 4 | `once` 的三事件接线：runner 前写 started、之后写 ended、接单轮预算（超时 timeout） | `src/codist/dispatch.py` | DRW-0016/T12 | **T03** | `{python} -m unittest tests.test_worker_contract.Events` |
| 5 | doctor 的 worker 漂移检查接线 | `src/codist/doctor.py` | DRW-0019/T03 | **T01** | `{python} -m unittest tests.test_worker_contract.Types` |

排期：1 与 5 在 T01（最先）；2 与 4 在 T03（事件闭集先于 `once` 接线，同一任务内顺序由步骤固定）；
3 在 T02。这样 `Types` 要的三轴记录字段、`Stage` 要的 `parse_spec` 形状、`Events` 要的事件闭集与
`once` 路径，分别在**消费它们之前**就位，也不存在“T02 要用 T03 才交付的东西”。五处都**不**改既有 payload 的语义
（只加可选字段，按 ARCH §7.1），也**不**新增事件类型之外的状态机。

**跨图依赖不写进机器块**：本图不 `depends_on` 别的图的任务——这五处不是“等别人交付”，而是本图
自己施工的改动（`depends_on` 表达“等上游产物”，写在这里会把“我施工”伪装成“我依赖”）。跨图这件事
用两处留痕代替：交付物里写清原属主（`infrastructure.reason`），收据里贴被改文件的 `sha256` 前后对照。
若督导决定改由原图重开施工，本图对应任务退化为“只消费、未改”，并在同一份收据里写这句——但那是
督导的裁决，不是本图留白的选项。

### 5.3 提交门的两条接口：本图只判拒绝面，不冒充提交门

REQ-148 的“没有收据不得提交”与 REQ-149 的“讨论提交必须含锚点候选判定”，**提交入口本身**归
DRW-0021（`submit` 模块，REQ-142/143）。本图不把它写成“已接线”，只交付可被它调用的两侧：

| 接口 | 本图交付什么 | 谁消费 | 消费方的验收 |
|---|---|---|---|
| `worker_receipt#require_receipt_for_submit(submission, requested)` | 返回“提交请求有没有合法收据”的判定：无收据或收据与 requested 不符 → 拒绝，合法收据 → 放行（`check_receipt` 是它的前置形状校验） | DRW-0021 的 `submit` | 提交入口必须调用它；对无收据/坏收据都必须拒绝，命令在 DRW-0021 的 Submit 类 |
| `worker_runtime#require_role(worker_type, event)` | 返回允许/拒绝 + `capability.denied` 所需字段；worker 写 coverage 最终判定被拒、写锚点**候选**判定允许 | DRW-0021 的 `submit`（讨论提交）与督导 | 讨论提交缺候选判定必须被拒，命令在 DRW-0021 的 Submit 类 |

本图的测试只断言这两侧**自身**的判定（`Receipt.test_c4` 直接验证 `require_receipt_for_submit(submission, requested)`：无收据 / 收据与 requested 不符 → 拒绝，合法收据 → 放行；`check_receipt` 只是它的前置形状校验，不在 c4 里冒充判定），`Authority` 断言 worker 写 coverage 最终判定被 `require_role` 拒；“提交入口真的调用了它们”由 DRW-0021 的 Submit 类证明。本图**不**声称提交门通过——那是 REQ-143 的事，也不在本图 scope 里。

### 5.4 三个模块的多任务符号分片

`worker_runtime` 由 T02（三轴）、T03（生命周期与预算）、T05（权限与自评审）各认领**不同的符号**，
模块级属主由 `handover` 指名 T02。`worker_config` 归 T01、`worker_receipt` 归 T04，单一认领。
符号分片与 DRW-0016 的 `prd`（T02 `check_file`/`confirm`、T03 `resign`）同形；
`module_claims` 因此会看到 `worker_runtime` 有三个 label，靠 `handover` 消歧。

## 6. 已知边界与未证明事项

1. **码表债（§4.4）**：6 个 M7 业务码/阻塞码未登记进码表，本图负例绑定已登记的拒绝码。要让阻塞码成为负例绑定值，必须先改 `code_registry` 的登记口径（经审批的 schema 变更，归专门的码表任务/M8）；本图**不承诺**任何“登记后自动收紧”，rev2 怎么写由那次变更决定。
2. **`confirmation` 无 `reason`（§4.5）**：范围说明只能在正文与 `capability_ref` 里。
3. **`ts/worker-config` 的 skill 描述一侧**：`skill_drift` 要读 `skills/` 下的描述；本图只判三者的
   **一致性**，不判 skill 内容对不对（那归评审）。施工轮若读不到 skill 清单，按漂移处理（fail-closed）。
4. **`review` 三态的 `pending`**：收据的 `pending` 只对代码 worker 的首次提交有效；代码评审
   `type=code` 归 M9，本图只保证字段存在与形状可判，不保证报告已经生成。
5. **T06 的集成复跑依赖八个契约类都在同一文件**：若 DRW-0021 施工轮把文件拆成多个，C-08 的
   八目标命令与 `tests.test_worker_contract.Docs` 需要随之改到新路径；命令显式列类名，所以
   DRW-0021 新增的类不会被本图的集成轮带上。
6. **出图不执行任何 case**：本图的 red 探针在施工轮前应保持失败；`drawing check` 只做静态判定，
   退 0 **不证明**任何一条 AC 已通过。
"""


def main() -> int:
    block = json.loads(json.dumps(BLOCK, ensure_ascii=False))
    body = json.dumps(block, ensure_ascii=False, indent=2)
    text = TITLE + "\n<!-- codist-drawing:begin -->\n```codist-drawing\n" + body + "\n```\n"
    OUT.write_text(text, encoding="utf-8")
    print("wrote", OUT, len(text.splitlines()), "lines")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
