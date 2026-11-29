"""生成 M10A 第一张图 DRW-0048（grant CLI / 关图依据 / 重派路由 / 预检）。

从 PRD 的 AC-212/216/218/227 取 case 命令，保证图纸步骤与验收逐字一致。
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from codist import drawing_schema, prd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "drawings/DRW-0048.md"
AC_CASES = {"AC-212": "T02", "AC-216": "T03", "AC-218": "T04", "AC-227": "T01"}
PRD_REV, PRD_HASH = 48, "7c555eacf96c7bb36dcf2fcce81f4fd011a0bb5a2e02b7cec97b344de7453452"
ARCH_REV, ARCH_HASH = 49, "df32f2461d22c437c1f479da2f5b18557e909fa81a67a0664b232aba95ff428e"
TEMPLATE = json.loads((ROOT / "run/m10/drw0046.json").read_text(encoding="utf-8"))


def cases_for(ac_id: str, block: dict) -> list[dict]:
    ac = next(item for item in block["acceptance"] if item["ac_id"] == ac_id)
    return ac["verify"]["cases"]


def steps_for(ac_id: str, block: dict, intents: list[str], suite: str) -> list[dict]:
    steps = []
    for position, case in enumerate(cases_for(ac_id, block), 1):
        steps.append({
            "n": position,
            "intent": "green",
            "do": intents[position - 1],
            "expect": f"C-{position:02d} 退出 0：`{ac_id}/{case['id']}` 的用例全绿；{intents[position - 1].split('。')[0]}。",
            "run": {"id": f"C-{position:02d}", "cmd": case["cmd"], "expect_exit": 0},
        })
    position = len(cases_for(ac_id, block))
    steps.append({
        "n": position + 1,
        "intent": "green",
        "do": f"跑整套 `{{python}} -m unittest {suite}`：逐条 case 之外再确认同一测试模块可整批执行（入口 EP 的 invoke 就是这条命令）。",
        "expect": f"C-{position + 1:02d} 退出 0：`{suite}` 整批全绿，且前面每条 {ac_id}/cN 的用例都在其中。",
        "run": {"id": f"C-{position + 1:02d}", "cmd": f"{{python}} -m unittest {suite}", "expect_exit": 0},
    })
    return steps


def task(
    tid: str, title: str, kind: str, deps: list[str], reason: str,
    expected: list[dict], must_not: list[str], deliverables: list[dict],
    traces: dict, declarations: dict, steps: list[dict],
) -> dict:
    return {
        "task_id": tid,
        "title": title,
        "kind": kind,
        "depends_on": deps,
        "order_reason": reason,
        "prerequisite": ["prd_registered(PRD-0001,48)", "milestone_confirmed(M10A)"],
        "expected": expected,
        "must_not": must_not,
        "deliverables": deliverables,
        "done_when": {
            "evidence": [f"C-{i:02d}" for i in range(1, len(steps) + 1)],
            "fail": [
                "任一 case 用例为红，或为过测试删改既有断言",
                "改门禁判据、码表、账本、图纸、评审记录或计划",
                "执行 Git 写操作",
            ],
        },
        "traces": traces,
        "touches": [],
        "declarations": declarations,
        "steps": steps,
    }


def declaration(created: list[str], modified: list[dict], authorities: list[str]) -> dict:
    base = TEMPLATE["tasks"][0]["declarations"]
    return {
        "authority_of": authorities,
        "owners": [],
        "writes": [],
        "created": created,
        "modified": modified,
        "contracts": base["contracts"],
        "time": base["time"],
        "determinism": base["determinism"],
        "error_taxonomy": ["business_reject", "input_error", "system_fault", "timeout"],
    }


def deliverable(did: str, name: str, shape: str, owner: str, why: str, req_refs: list[str]) -> dict:
    return {
        "id": did,
        "kind": "artifact",
        "name": name,
        "shape": shape,
        "infrastructure": {"owner": owner, "reason": why},
        "req_refs": req_refs,
    }


def main() -> None:
    prd_block, problems = prd.read_document(ROOT / "prd/PRD-0001.md")
    if problems or prd_block is None:
        raise SystemExit(f"PRD 读不出：{problems[:2]}")

    traces = {
        "prd": {"id": "PRD-0001", "rev": PRD_REV, "hash": PRD_HASH},
        "req_refs": ["REQ-186", "REQ-190", "REQ-192", "REQ-201"],
        "ac_refs": ["AC-212", "AC-216", "AC-218", "AC-227"],
    }

    t01_steps = steps_for("AC-227", prd_block, [
        "建 `src/codist/grant.py`：`record` 写 `grant.recorded`（object/reason/expires_at/authorization/scope.kind 闭集）、`list` 按 kind 与过期筛选、`revoke` 写 `grant.revoked` 并把依赖授权标失效；四类 kind 各跑一条。",
        "`list` 判过期：把一条 `expires_at` 设到过去，`list` 必须标出它，并使 REQ-184 的未结算分配重新变红（与 `arch headroom` 联动）。",
        "同一对象重复 `record` 未 `revoke` 时，`list` 报冲突并给 fix，不静默覆盖。",
        "没有 `--capability-ref` 时 `record` 拒绝写入，账本零新增事件。",
    ], suite="tests.test_m10_grant")
    t02_steps = steps_for("AC-212", prd_block, [
        "`drawing.close` 的 `basis` 缺省路径保持今天的行为：历史 25 条 `drawing.closed` 逐字不受影响。",
        "`historical_pre_ledger` 的五条判据（已注册、task/dispatch 事件为 0、里程碑已收口、未重开、有 capability_ref）任一不满足即拒关。",
        "`superseded_chain`：终点未受理、链断或成环时拒关。",
        "关图事件带完整 `basis`，收口报告按三种依据分栏（`verified` 只由 `accepted_task` 产生）。",
        "`historical_pre_ledger` 关图不产生任何 `task.*`/`dispatch.*` 事件（负例：试图补事件即拒）。",
        "`basis` 不能成为绕过：改一个字节后 `ledger verify --full` 仍能抓到。",
    ], suite="tests.test_m10_close_basis")
    t03_steps = steps_for("AC-216", prd_block, [
        "`worker run` 增 `--dispatch-target <DRW>/<T>`：任务已激活、图纸未关、写集不变才放行，由督导记账。",
        "已关图、已受理、写集变化的任务拒绝重派。",
        "`flow_model.BLOCKED_CODES` 增 `BLOCK_NO_ROUTE`，无路可派时如实落 `task.blocked` 并进可重派清单。",
        "`--dispatch-target` 与既有 `--target` 同时给出时拒绝，并指出二选一。",
    ], suite="tests.test_m10_redispatch")
    t04_steps = steps_for("AC-218", prd_block, [
        "`codist.doctor --preflight worker|supervisor` 逐项检查（解释器与 tzdata、仓外可写 TEMP、Git 工作树、模型名、遗留唤醒包、图纸漂移与 pin、未来时间事件、棘轮余量），坏环境每项报码与 fix。",
        "派工器先跑预检：不过则不起通道、不扣尝试次数，并把 `TEMP/TMP` 自动指到仓外可写目录。",
    ], suite="tests.test_m10_preflight")

    tasks = [
        task("T01", "统一授权命令 `codist.grant`：record/list/revoke 与四类 scope.kind",
             "build", [],
             "A 段其余任务（棘轮额度、历史关图、到期债顺延）都要「操作员授权一次」；现在 16 条 grant.recorded 全是一次性脚本写的，没有统一入口。先把这条底座立起来，后面三张图不再各自发明授权写法。",
             [
                 {"id": "X-01", "kind": "machine", "run": "C-01", "assert": "四类 `scope.kind` 各能 record/list/revoke 一次，账本事件形状过 `ledger_shapes`。"},
                 {"id": "X-02", "kind": "machine", "run": "C-02", "assert": "过期授权被 `list` 标出；依赖它的未结算分配（REQ-184）重新变红。"},
                 {"id": "X-03", "kind": "machine", "run": "C-03", "assert": "同对象重复 record 未 revoke 时 `list` 报冲突并给 fix。"},
                 {"id": "X-04", "kind": "machine", "run": "C-04", "assert": "缺 `--capability-ref` 时拒绝写入，账本零新增事件。"},
             ],
             ["不得放宽 `grant.recorded` 的允许角色（只有 supervisor）",
              "不得新增事件类型或改既有事件形状（只复用 `grant.recorded`/`grant.revoked`）",
              "不得改账本、图纸、评审记录、计划或队列状态",
              "不得执行任何 Git 写操作"],
             [deliverable("D-01", "src/codist/grant.py",
                          "新 service 模块：`record`/`list`/`revoke` 三个子命令；唯一写入口是 `ledger_store.Ledger.append`（`grant.recorded`/`grant.revoked`）；`scope.kind` 闭集 fastlane@1 / ratchet_headroom@1 / historical_close@1 / evidence_waiver@1；缺 capability_ref 即拒；≤400 行",
                          "grant", "ARCH rev49 新增的 planned 模块；本任务是它的唯一生产者", ["REQ-201"]),
              deliverable("D-02", "tests/test_m10_grant.py",
                          "新建离线套件：四类 kind 的 record/list/revoke、过期标记与分配失效、重复授权冲突、缺 capability_ref 拒绝",
                          "T01", "新模块的离线证据", ["REQ-201"])],
             {**traces, "req_refs": ["REQ-201"], "ac_refs": ["AC-227"]}, declaration(["src/codist/grant.py", "tests/test_m10_grant.py"], [], ["grant#GrantCli"]), t01_steps),
        task("T02", "图纸终态：`drawing.closed` 增 `basis` 与五条判据",
             "build", ["T01"],
             "T01 立的授权命令是 `historical_pre_ledger` 的 fifth 判据来源；关图规则本身只动 `drawing.close` 一处谓词与一个可选字段，先做它可以把 46 张图的终态一次结清。",
             [
                 {"id": "X-01", "kind": "machine", "run": "C-01", "assert": "`basis` 缺省时行为与今天逐字相同，历史事件不受影响。"},
                 {"id": "X-02", "kind": "machine", "run": "C-02", "assert": "`historical_pre_ledger` 五条判据任一不满足即拒。"},
                 {"id": "X-03", "kind": "machine", "run": "C-03", "assert": "`superseded_chain` 终点未受理、链断或成环时拒。"},
                 {"id": "X-04", "kind": "machine", "run": "C-04", "assert": "关图事件带完整 `basis`，报告按三种依据分栏。"},
                 {"id": "X-05", "kind": "machine", "run": "C-05", "assert": "`historical_pre_ledger` 不产生任何 task/dispatch 事件。"},
                 {"id": "X-06", "kind": "machine", "run": "C-06", "assert": "`basis` 不使 `ledger verify --full` 被绕过。"},
             ],
             ["不得补造任何 `task.*`/`dispatch.*` 事件",
              "不得把 `historical_pre_ledger` 计入 `verified` 栏",
              "不得改账本、图纸、评审记录、计划或队列状态",
              "不得执行任何 Git 写操作"],
             [deliverable("D-01", "src/codist/drawing.py",
                          "`close_drawing` 增 `basis` 参数与谓词：`accepted_task`（缺省）/`superseded_chain`/`historical_pre_ledger`；五条判据读同一份已验证事件；`drawing.closed` payload 加可选 `basis`；不开新事件类型",
                          "drawing", "既有 io 模块；只加一个谓词分支与一个可选字段", ["REQ-186"]),
              deliverable("D-02", "tests/test_m10_close_basis.py",
                          "新建离线套件：缺省行为不变、五条判据逐条负例、替代链断/环、basis 入报告、无事件补造、账本校验",
                          "T02", "关图规则的离线证据", ["REQ-186"])],
             {**traces, "req_refs": ["REQ-186"], "ac_refs": ["AC-212"]}, declaration(["tests/test_m10_close_basis.py"], [{"path": "src/codist/drawing.py", "reason": "T02：`close_drawing` 增 `basis` 谓词与可选字段"}], ["drawing#close_drawing"]), t02_steps),
        task("T03", "显式重派 `--dispatch-target` 与 `BLOCK_NO_ROUTE`",
             "build", ["T01"],
             "收口后任务卡在 CURRENT 是 M9 末期的实际痛点；它与 T01 无写集交集，可与 T02 并行，但排在 T01 之后是因为重派记录要用统一授权入口写 capability_ref。",
             [
                 {"id": "X-01", "kind": "machine", "run": "C-01", "assert": "已收口里程碑中的激活任务可用 `--dispatch-target` 重派。"},
                 {"id": "X-02", "kind": "machine", "run": "C-02", "assert": "已关图、已受理或写集变化的任务拒绝重派。"},
                 {"id": "X-03", "kind": "machine", "run": "C-03", "assert": "无路可派时如实落 `BLOCK_NO_ROUTE`。"},
                 {"id": "X-04", "kind": "machine", "run": "C-04", "assert": "两个路由开关互斥，同时给出即拒。"},
             ],
             ["不得绕过 `codist.next` 的既有断言路径（新开关是显式路由，不是放宽）",
              "不得改账本、图纸、评审记录、计划或队列状态",
              "不得执行任何 Git 写操作"],
             [deliverable("D-01", "src/codist/worker.py",
                          "`run` 子命令增 `--dispatch-target`；与 `--target` 互斥；校验任务已激活、图纸未关、写集不变；记账走统一 capability",
                          "worker", "既有 cli 模块；只加显式路由开关", ["REQ-190"]),
              deliverable("D-02", "src/codist/flow_model.py",
                          "`BLOCKED_CODES` 闭集增 `BLOCK_NO_ROUTE`（对象 kind=task，计入可重派清单）",
                          "flow_model", "既有 domain 模块；只加一条阻塞码", ["REQ-190"]),
              deliverable("D-03", "tests/test_m10_redispatch.py",
                          "新建离线套件：显式重派、四种拒派、BLOCK_NO_ROUTE、开关互斥",
                          "T03", "重派路由的离线证据", ["REQ-190"])],
             {**traces, "req_refs": ["REQ-190"], "ac_refs": ["AC-216"]}, declaration(["tests/test_m10_redispatch.py"], [
                 {"path": "src/codist/worker.py", "reason": "T03：增 `--dispatch-target` 显式路由"},
                 {"path": "src/codist/flow_model.py", "reason": "T03：`BLOCKED_CODES` 增 `BLOCK_NO_ROUTE`"},
             ], ["worker#main", "flow_model#handle_failure"]), t03_steps),
        task("T04", "开图前预检：`doctor --preflight` 与派工器自动设置仓外 TEMP",
             "build", ["T01"],
             "M9 的两类白等（仓内 TEMP 挂死、`wait` 无超时）在 worker 侧还会复现；预检是 A 段其余任务每轮都要跑的命令，所以与本图同批交付，但排在最后以免阻塞前三条的主链路。",
             [
                 {"id": "X-01", "kind": "machine", "run": "C-01", "assert": "坏环境下每项报出对应码与 fix。"},
                 {"id": "X-02", "kind": "machine", "run": "C-02", "assert": "预检失败不起通道、不扣尝试次数，TEMP 自动指到仓外。"},
             ],
             ["不得把预检失败降级成警告", "不得改 `.codist/agents.json` 的既有配置语义",
              "不得改账本、图纸、评审记录、计划或队列状态", "不得执行任何 Git 写操作"],
             [deliverable("D-01", "src/codist/doctor.py",
                          "增 `--preflight worker|supervisor`：八项检查各给码与 fix；返回结构化结果供派工器消费",
                          "doctor", "既有 cli 模块；只加预检子命令", ["REQ-192"]),
              deliverable("D-02", "tests/test_m10_preflight.py",
                          "新建离线套件：八项各一例坏环境、预检失败不起通道且不扣次数",
                          "T04", "预检的离线证据", ["REQ-192"])],
             {**traces, "req_refs": ["REQ-192"], "ac_refs": ["AC-218"]}, declaration(["tests/test_m10_preflight.py"], [{"path": "src/codist/doctor.py", "reason": "T04：增 `--preflight` 与八项检查"}], ["doctor#main"]), t04_steps),
    ]

    entrypoints = []
    for index, tid in enumerate(("T01", "T02", "T03", "T04"), 1):
        suite = {"T01": "tests.test_m10_grant", "T02": "tests.test_m10_close_basis",
                 "T03": "tests.test_m10_redispatch", "T04": "tests.test_m10_preflight"}[tid]
        cmd = f"{{python}} -m unittest {suite}"
        entrypoints.append({
            "id": f"EP-0{index}", "kind": "test", "created_by": tid,
            "invoke": cmd, "auth": "none", "limits": {"timeout_s": 1800},
            "e2e": {"cmd": cmd, "expect_exit": 0},
        })

    wiring = [
        {"id": "W-01", "from": "entrypoint:EP-01", "to": "grant#GrantCli",
         "negative_case": "若 `grant` 允许缺 capability_ref 写入、或把过期授权当有效，EP-01 的对应用例必须仍红。",
         "e2e": {"cmd": "{python} -m unittest tests.test_m10_grant", "expect_exit": 0},
         "negative": {"cmd": "{python} -m unittest tests.test_m10_grant.Grant.test_capability_ref_required", "expect_exit": 0, "error_code": "E_FIELD_OUT_OF_RANGE"}},
        {"id": "W-02", "from": "entrypoint:EP-02", "to": "drawing#close_drawing",
         "negative_case": "若 `close_drawing` 接受未受理的收口任务、或为 `historical_pre_ledger` 补造 task 事件，EP-02 的对应用例必须仍红。",
         "e2e": {"cmd": "{python} -m unittest tests.test_m10_close_basis", "expect_exit": 0},
         "negative": {"cmd": "{python} -m unittest tests.test_m10_close_basis.CloseBasis.test_historical_preconditions", "expect_exit": 0, "error_code": "E_FIELD_OUT_OF_RANGE"}},
        {"id": "W-03", "from": "entrypoint:EP-03", "to": "worker#main",
         "negative_case": "若 `worker run` 把 `--dispatch-target` 当断言而不是显式路由、或允许两个开关同时生效，EP-03 的对应用例必须仍红。",
         "e2e": {"cmd": "{python} -m unittest tests.test_m10_redispatch", "expect_exit": 0},
         "negative": {"cmd": "{python} -m unittest tests.test_m10_redispatch.Redispatch.test_flags_mutually_exclusive", "expect_exit": 0, "error_code": "E_FIELD_OUT_OF_RANGE"}},
        {"id": "W-05", "from": "entrypoint:EP-03", "to": "flow_model#handle_failure",
         "negative_case": "若 `BLOCK_NO_ROUTE` 没进阻塞码闭集，`task.blocked` 会拒收它，EP-03 的 c3 必须仍红。",
         "e2e": {"cmd": "{python} -m unittest tests.test_m10_redispatch", "expect_exit": 0},
         "negative": {"cmd": "{python} -m unittest tests.test_m10_redispatch.Redispatch.test_block_no_route", "expect_exit": 0, "error_code": "E_FIELD_OUT_OF_RANGE"}},
        {"id": "W-04", "from": "entrypoint:EP-04", "to": "doctor#main",
         "negative_case": "若预检把致命项降成警告、或在失败时仍起通道，EP-04 的对应用例必须仍红。",
         "e2e": {"cmd": "{python} -m unittest tests.test_m10_preflight", "expect_exit": 0},
         "negative": {"cmd": "{python} -m unittest tests.test_m10_preflight.Preflight.test_preflight_blocks_channel", "expect_exit": 0, "error_code": "E_FIELD_OUT_OF_RANGE"}},
    ]

    block = {
        "schema": "codist/drawing@7",
        "drawing_id": "DRW-0048",
        "revision": 1,
        "milestone": "M10A",
        "title": "M10A 第一刀：统一授权命令、三种关图依据、显式重派与开图前预检",
        "prd": {"id": "PRD-0001", "rev": PRD_REV, "hash": PRD_HASH},
        "architecture": {
            "arch": {"arch_id": "ARCH-0001", "revision": ARCH_REV, "hash": ARCH_HASH},
            "layers": TEMPLATE["architecture"]["layers"],
            "modules": [
                {"id": "grant", "layer": "service", "path_prefix": "src/codist/grant.py",
                 "responsibility": "授权生命周期：record/list/revoke 与 scope.kind 闭集判定",
                 "change_reason": "M10A（REQ-201 / AC-227）：ARCH rev49 新增的 planned 模块，本图转正为第一条落盘实现"},
                {"id": "drawing", "layer": "cli", "path_prefix": "src/codist/drawing.py",
                 "responsibility": "图纸校验、修订与图级收口",
                 "change_reason": "M10A（REQ-186 / AC-212）：close_drawing 增 basis 谓词与可选字段"},
                {"id": "worker", "layer": "cli", "path_prefix": "src/codist/worker.py",
                 "responsibility": "worker 入口与三轴断言、显式路由",
                 "change_reason": "M10A（REQ-190 / AC-216）：增 --dispatch-target 并与其他开关互斥"},
                {"id": "flow_model", "layer": "domain", "path_prefix": "src/codist/flow_model.py",
                 "responsibility": "阻塞码闭集与失败档位判定",
                 "change_reason": "M10A（REQ-190 / AC-216）：BLOCKED_CODES 增 BLOCK_NO_ROUTE"},
                {"id": "doctor", "layer": "cli", "path_prefix": "src/codist/doctor.py",
                 "responsibility": "环境自检与预检入口",
                 "change_reason": "M10A（REQ-192 / AC-218）：增 --preflight worker|supervisor 八项检查"},
            ],
            "forbidden_edges": TEMPLATE["architecture"]["forbidden_edges"],
            "ceilings": {"file_lines": 2200, "method_lines": 150, "type_members": 24},
            "entrypoints": entrypoints,
            "wiring": wiring,
        },
        "entry": "T01",
        "scope": {"req_refs": ["REQ-186", "REQ-190", "REQ-192", "REQ-201"],
                  "ac_refs": ["AC-212", "AC-216", "AC-218", "AC-227"]},
        "handover": [
            {"module": "drawing", "to_drawing": "DRW-0048", "to_task": "T02", "capability_ref": "operator@2026-11-29:m10-scope-v2#DRW48-handover"},
            {"module": "worker", "to_drawing": "DRW-0048", "to_task": "T03", "capability_ref": "operator@2026-11-29:m10-scope-v2#DRW48-handover"},
            {"module": "flow_model", "to_drawing": "DRW-0048", "to_task": "T03", "capability_ref": "operator@2026-11-29:m10-scope-v2#DRW48-handover"},
            {"module": "doctor", "to_drawing": "DRW-0048", "to_task": "T04", "capability_ref": "operator@2026-11-29:m10-scope-v2#DRW48-handover"},
        ],
        "forbidden": [
            ".git/**", "prd/**", "arch/**", "drawings/**", "ledger/**", "reviews/**",
            "reqdiscuss/**", "run/supervisor/**", "dispatch/**/dry-run.md",
            "src/codist/supervisor*.py", ".codist/agents.json",
        ],
        "tasks": tasks,
    }
    block["confirmation"] = {
        "by": "supervisor",
        "at": datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds"),
        "capability_ref": "operator@2026-11-29:m10-scope-v2#DRW48",
        "drawing_hash": drawing_schema.drawing_hash(block),
    }

    prose = f"""# DRW-0048：M10A 第一刀——统一授权命令、三种关图依据、显式重派与开图前预检

> 里程碑：M10A（plan rev32，seq 1292）。PRD rev48 / ARCH rev49。
> 范围：`REQ-186`（图纸终态三种依据）、`REQ-190`（显式重派）、`REQ-192`（开图前预检）、`REQ-201`（统一授权命令）。
> 四个任务各自的验收命令与 PRD 的 `AC-212` / `AC-216` / `AC-218` / `AC-227` 逐字一致；测试模块由本图新建。

## 为什么这四刀先切

A 段其余项（棘轮额度与行限配置、仪式命令化、D 缺陷、到期债、发布卫生）都要先有「操作员授权一次」这个动作，
所以 `REQ-201` 是底座；`REQ-186` 让 46 张图一次结清终态，是收口账的前提；`REQ-190` 解决收口后任务卡死的真实痛点；
`REQ-192` 是后面每一轮派工都要跑的预检。四项互不依赖（T03/T04 只依赖 T01 的授权入口），可以并行施工。

```codist-drawing
{json.dumps(block, ensure_ascii=False, indent=2)}
```
"""
    OUT.write_text(prose, encoding="utf-8", newline="\n")
    print("written", OUT, "tasks", len(tasks), "hash", block["confirmation"]["drawing_hash"])


if __name__ == "__main__":
    main()
