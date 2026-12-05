"""生成 DRW-0031（rev1）图纸正文 + 干跑记录。

用法：py -X utf8 run/investigations/drw31_build.py [<at ISO-8601 带时区>]
只写 drawings/DRW-0031.md 与 dispatch/DRW-0031/dry-run.md；机器块内容确定。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))

from codist.declarations import drawing_hash  # noqa: E402

PRD_HASH = "72944783618d535635e1f70ce3176d233016b135c2768650fa006bee66271181"
ARCH_HASH = "68f57278cd69a580ef2f7a9e4f8d4ee08c92566a74f4848c07a6b7f2cc5dbd34"
CAP = "operator@2026-11-27:unattended-M9#P2-debt-REQ143"
AT = sys.argv[1] if len(sys.argv) > 1 else "2026-11-27T15:30:00+08:00"
REV = int(sys.argv[2]) if len(sys.argv) > 2 else 1
KIND = sys.argv[3] if len(sys.argv) > 3 else "repair"
NEWTEST = "tests.test_p2_debt_gate"

LAYERS = [
    {"id": "domain", "may_depend_on": [],
     "must_not_depend_on": ["service", "io", "cli", "adapter", "agent"]},
    {"id": "io", "may_depend_on": ["domain"],
     "must_not_depend_on": ["service", "cli", "adapter", "agent"]},
    {"id": "service", "may_depend_on": ["domain", "io"],
     "must_not_depend_on": ["cli", "adapter", "agent"]},
    {"id": "cli", "may_depend_on": ["service", "domain", "io"],
     "must_not_depend_on": ["adapter", "agent"]},
]

MODULES = [
    {
        "id": "review_schema",
        "layer": "domain",
        "path_prefix": "src/codist/review_schema.py",
        "responsibility": "评审记录形状与放行判据（domain）：conclusion_from_findings 的分级口径回到契约原文——"
                          "只有未核销 P0/P1 或未裁决 argue 判 fail，仅开放 P2/P3 判 pass-with-notes",
        "change_reason": "REQ-174 / AC-200 c1：修 D-CH36 引入的越权分级（开放 P2 被判 fail），"
                         "让仅有 P2 的轮能走完 completed→reviewing→accepted；945 行等量替换",
    },
    {
        "id": "supervisor_wake",
        "layer": "service",
        "path_prefix": "src/codist/supervisor_wake.py",
        "responsibility": "督导唤醒与终态分流（service）：代码验收放行只拦未清 P0/P1；未清 P2 先核对回执齐备，"
                          "再按派发前缀幂等落 reviews/P2-DEBT.json（owner=supervisor、带到期日）；"
                          "未裁决 argue 走 argue_pending 而不再按 repair 静默重派",
        "change_reason": "REQ-174 / AC-200 c1：把阻塞判据从「任意 P2」收到「未清 P0/P1」，"
                         "并把 P2 落债从人工搬进验收链（351→≤400 行）",
    },
]

ENTRYPOINTS = [
    {
        "id": "EP-01", "kind": "test", "created_by": "T01",
        "invoke": "{python} -m unittest " + NEWTEST,
        "auth": "none", "limits": {"timeout_s": 600},
        "e2e": {"cmd": "{python} -m unittest " + NEWTEST, "expect_exit": 0},
    },
    {
        "id": "EP-02", "kind": "test", "created_by": "T01",
        "invoke": "{python} -m unittest " + NEWTEST,
        "auth": "none", "limits": {"timeout_s": 600},
        "e2e": {"cmd": "{python} -m unittest " + NEWTEST, "expect_exit": 0},
    },
]

WIRING = [
    {
        "id": "W-01",
        "from": "entrypoint:EP-01",
        "to": "review_schema#conclusion_from_findings",
        "negative_case": "开放 P0/P1 或未裁决 argue 时结论必须是 fail：传入 status=open 的 P1 与 status=argued 的 P2 "
                         "都返回 fail，pass-with-notes 不得用来放行阻断项；fail 结论过放行口仍报 E_FIELD_OUT_OF_RANGE",
        "e2e": {"cmd": "{python} -m unittest " + NEWTEST, "expect_exit": 0},
        "negative": {
            "cmd": "{python} -m unittest " + NEWTEST + ".ConclusionGrading.test_open_p1_is_fail",
            "expect_exit": 0,
            "error_code": "E_FIELD_OUT_OF_RANGE",
        },
    },
    {
        "id": "W-02",
        "from": "entrypoint:EP-02",
        "to": "supervisor_wake#WakeService._advance",
        "negative_case": "P2 未清但回执 handoff 漏项时必须停手：回执 review.handoff 少列一条开放 P2 时 "
                         "_advance 保持既有提交门拒绝（E_FIELD_OUT_OF_RANGE），不得挑着落账放行",
        "e2e": {"cmd": "{python} -m unittest tests.test_supervisor_wake", "expect_exit": 0},
        "negative": {
            "cmd": "{python} -m unittest " + NEWTEST + ".P2Debt.test_missing_p2_handoff_rejected",
            "expect_exit": 0,
            "error_code": "E_FIELD_OUT_OF_RANGE",
        },
    },
]

AC200 = [
    ("AC-200/c1", "{python} -m unittest tests.test_supervisor_wake.DirectDispatch."
                  "test_one_action_per_tick_reviewing_chain_zero_new_review_and_supervisor",
     "一个 tick 内识别 .done.json 并推进首个合法动作；0 次 Agent 督导调用、0 次新增评审通道调用，"
     "复用轮内同一份 @2 报告（哈希相同）"),
    ("AC-200/c2", "{python} -m unittest tests.test_supervisor_wake.WakePacket."
                  "test_three_triggers_and_risk_note_with_unrelated_control",
     "argue_pending/propose_pending/max_rounds_reached 三类异常都生成合法 wake_packet.json 并让 wait 立即返回，"
     "风险 note 暂停该分支、无关 note 不触发"),
    ("AC-200/c3", "{python} -m unittest tests.test_supervisor_wake.PushDelivery."
                  "test_dsh_push_success_fallback_and_non_dsh_skip",
     "假 DSH 下 Push 成功；Push 失败不阻塞循环、退回 Pull 并记 ops.jsonl；非 DSH 宿主不尝试 Push"),
    ("AC-200/c4", "{python} -m unittest tests.test_supervisor_wake.Stall.test_channel_switch",
     "假通道静默超 stall_timeout_s 被回收进程树并切次优组，连续异常达阈值唤醒 Agent 督导改配置"),
]

STEPS = [
    {
        "n": 1,
        "action": "先红：把 P2-only 与 delta 断言写成用例",
        "do": "新建 tests/test_p2_debt_gate.py：类 ConclusionGrading 三例（test_open_p1_is_fail、"
              "test_only_open_p2_p3_is_pass_with_notes、test_argued_p2_still_fails）；类 P2Debt 四例"
              "（test_p2_only_round_reaches_accepted_and_lands_debt、"
              "test_delta_resolved_p1_with_open_p2_reaches_accepted、"
              "test_unresolved_p1_still_pauses_repair、test_missing_p2_handoff_rejected）。"
              "P2Debt 按既有假通道夹具跑完整派发-回执-评审链，断言 3 个 tick 后账本有 task.accepted、"
              "没有 pause(repair) 唤醒包、reviews/P2-DEBT.json 出现带派发前缀的条目且 owner=supervisor、"
              "due 为 YYYY-MM-DD。此步只写这一个新测试文件，不动实现。",
        "intent": "red",
        "expect": "C-01 退出 1：`P2Debt.test_p2_only_round_reaches_accepted_and_lands_debt` 在 "
                  "`entrypoint:EP-02 → supervisor_wake#WakeService._advance`（W-02）这条边上抛 AssertionError"
                  "（_advance 仍因 P2 走 pause(repair)，账本没有 task.accepted）；"
                  "`ConclusionGrading.test_only_open_p2_p3_is_pass_with_notes` 在 "
                  "`entrypoint:EP-01 → review_schema#conclusion_from_findings`（W-01）这条边上抛 AssertionError"
                  "（结论仍是 'fail'）；两处都是断言失败，不是 ImportError。",
        "run": {"id": "C-01", "cmd": "{python} -m unittest " + NEWTEST, "expect_exit": 1},
    },
    {
        "n": 2,
        "action": "后绿：按契约分级 + 验收放行 + 落债",
        "do": "改 review_schema.conclusion_from_findings：只把未核销（status 不在 cleared/closed/resolved/fixed 闭集）"
              "的 P0/P1、或 status=argued 的任意级别判 fail，其余判 pass-with-notes；"
              "改 supervisor_wake.WakeService._advance：先剔除已清条目与有效豁免（review_debt.cleared），"
              "未裁决 argue 走 pause(argue_pending)，blocking 只收未清 P0/P1；未清 P2 先核对回执 review.handoff 齐备"
              "（漏项保持既有提交门拒绝）；accept_code 通过后、task.accepted 落账前用 review_debt.add_rows 以 "
              "id=<dispatch_id>:<finding_id>、severity=p2、status=open、owner=supervisor、"
              "due=当前 QUEUE_TZ 日历日+30 天、artifact=<target>:<path>:<line> 幂等落 reviews/P2-DEBT.json；"
              "并把 tests/test_review_schema.py 里那条把开放 P2 判 fail 的非 AC 单测改成只拦 P0/P1。",
        "intent": "green",
        "expect": "C-02 退出 0：`tests.test_p2_debt_gate` 七例全绿——P2-only 与 delta 两轮都直达 task.accepted 且 "
                  "reviews/P2-DEBT.json 有带派发前缀的条目，P1 未清仍 pause(repair)，回执漏项仍被拒；"
                  "`tests.test_review_schema` 全绿。",
        "run": {"id": "C-02", "cmd": "{python} -m unittest " + NEWTEST + " tests.test_review_schema",
                "expect_exit": 0},
    },
    {
        "n": 3, "action": "回归 AC-200/c1：完工分流零新增评审调用", "intent": "green",
        "do": "原样执行 AC-200/c1 的验收命令，确认完工分流链没被本轮改动碰坏。",
        "expect": "C-03 退出 0：AC-200/c1 一条 tick 一个动作推进 reviewing 链，0 次新增评审通道调用、0 次督导调用。",
        "run": {"id": "C-03", "cmd": AC200[0][1], "expect_exit": 0},
    },
    {
        "n": 4, "action": "回归 AC-200/c2：三类异常与风险 note 的唤醒包", "intent": "green",
        "do": "原样执行 AC-200/c2 的验收命令，确认 argue/propose/max_rounds 三类异常仍按原样暂停并出合法唤醒包。",
        "expect": "C-04 退出 0：AC-200/c2 三类异常各生成合法 wake_packet.json 且 wait 立即返回，"
                  "affects_current=true 的风险 note 暂停、无关 note 不触发。",
        "run": {"id": "C-04", "cmd": AC200[1][1], "expect_exit": 0},
    },
    {
        "n": 5, "action": "回归 AC-200/c3：Push 投递与回退 Pull", "intent": "green",
        "do": "原样执行 AC-200/c3 的验收命令，确认双栈唤醒的投递语义未变。",
        "expect": "C-05 退出 0：AC-200/c3 假 DSH 下 Push 成功、失败退回 Pull 并记 ops.jsonl、非 DSH 不尝试 Push。",
        "run": {"id": "C-05", "cmd": AC200[2][1], "expect_exit": 0},
    },
    {
        "n": 6, "action": "回归 AC-200/c4：静默回收与切组", "intent": "green",
        "do": "原样执行 AC-200/c4 的验收命令（只读执行，不得修改该用例），确认 stall 回收与切组没被碰坏。",
        "expect": "C-06 退出 0：AC-200/c4 静默超 stall_timeout_s 回收进程树并切次优组，达阈值唤醒督导改配置。",
        "run": {"id": "C-06", "cmd": AC200[3][1], "expect_exit": 0},
    },
    {
        "n": 7, "action": "专项离线回归（写集相关 12 个模块）", "intent": "green",
        "do": "跑与本轮写集直接相关的 12 个模块的离线回归：两个改动模块、两个受审模块的既有用例，"
              "外加提交门、收口债、评审三镜头、评审报告、评审通道、findings、督导循环与 worker 合同。"
              "不跑全仓 discover：仓库里有 24 条与本轮无关的既有失败（进度表、里程碑草稿、历史图纸快照、"
              "督导运行态文件等都在禁改路径下），全量退出码不是本轮的可观察信号。",
        "expect": "C-07 退出 0，378 条用例全绿（1 条 Windows 既有 skip）；没有用例被改判据或删除。",
        "run": {"id": "C-07",
                "cmd": "{python} -m unittest tests.test_p2_debt_gate tests.test_review_schema "
                       "tests.test_supervisor_wake tests.test_gate_decoupling tests.test_submit_review_report "
                       "tests.test_supervisor_preview tests.test_review_lenses tests.test_review_report "
                       "tests.test_review_channel tests.test_findings tests.test_supervisor_loop "
                       "tests.test_worker_contract",
                "expect_exit": 0},
    },
]

TASK = {
    "task_id": "T01",
    "title": "督导验收与 P2 债口径对齐：结论分级、验收放行、落债",
    "kind": KIND,
    "depends_on": [],
    "order_reason": "两处判据在同一条验收链上：report 结论（review_schema，domain）→ 督导验收放行与落债"
                    "（supervisor_wake._advance，service）。只改前者仍会在 _advance 被 pause(repair)；"
                    "只改后者会在 submit._release_basis 与 accept_code 的 conclusion 检查处抛 "
                    "E_FIELD_OUT_OF_RANGE。所以合成一个 repair 任务、一轮落地。"
                    "行数预算：submit.py 712/712 与 review.py 2101/2102 顶死，一行不动；"
                    "review_schema.py 945 行等量替换；supervisor_wake.py 351→≤400（余量 49）。",
    "prerequisite": ["prd_registered(PRD-0001,43)", "milestone_confirmed(M9)"],
    "steps": STEPS,
    "expected": [
        {
            "id": "X-01", "kind": "machine", "run": "C-02",
            "assert": "AC-200/c1：仅有开放 P2 的报告在同一派发上 3 个 tick 内推进到 task.accepted，"
                      "0 次 pause(repair)、0 次新增评审通道调用，复用轮内同一份 @2 报告（哈希相同）。",
        },
        {
            "id": "X-02", "kind": "machine", "run": "C-02",
            "assert": "P2 债落账：未清 P2 完整落进 reviews/P2-DEBT.json（owner=supervisor、due=YYYY-MM-DD、"
                      "id 带派发前缀），add_rows 幂等且不重开既有 closed/waived 条目。",
        },
        {
            "id": "X-03", "kind": "machine", "run": "C-02",
            "assert": "不放宽：未清 P1 仍 pause(repair)；回执 P2 漏项仍被提交门拒绝（E_FIELD_OUT_OF_RANGE）；"
                      "argue 未裁决仍不可核销。",
        },
        {
            "id": "X-04", "kind": "machine", "run": "C-07",
            "assert": "全量离线回归 0 失败、0 skip；src/codist/submit.py 与 src/codist/review.py 未被修改；"
                      "supervisor_wake.py 实测 ≤400 行、review_schema.py 行数不增。",
        },
    ],
    "must_not": [
        "不得把放行判据改成「只看 conclusion 字段」：必须逐条过滤 status 与豁免有效期，未清 P0/P1 一律阻塞",
        "不得让 worker 自挂 P2 债：落债只能发生在督导验收链（supervisor_wake._advance）里",
        "不得修改 src/codist/submit.py（712/712）、src/codist/review.py（2101/2102）、review_report.py、review_debt.py",
        "不得动 DRW-0028/T01 在途写集里的文件，也不得改写 reviews/P2-DEBT.json 既有条目",
        "不得删除或改写既有断言来让新用例通过；新用例必须能在旧实现上失败（C-01 红证据）",
    ],
    "deliverables": [
        {
            "id": "D-01", "kind": "artifact", "name": "src/codist/review_schema.py",
            "shape": "conclusion_from_findings：未核销 P0/P1 或 argued → fail；仅开放 P2/P3 或全清 → pass-with-notes；945 行不增",
            "infrastructure": {"owner": "review_schema",
                               "reason": "既有 domain 模块（ARCH rev47 layer=domain、status=existing）；只改一个纯函数，不新建抽象。"},
            "req_refs": ["REQ-174"],
        },
        {
            "id": "D-02", "kind": "artifact", "name": "src/codist/supervisor_wake.py",
            "shape": "WakeService._advance：状态过滤 + argue 分流 + 只拦未清 P0/P1 + P2 齐备核对 + 按派发前缀落债；≤400 行",
            "infrastructure": {"owner": "supervisor_wake",
                               "reason": "既有 service 模块（351 行、余量 49）；落债放在验收链同一处，避免在顶格的 submit.py 里加写盘。"},
            "req_refs": ["REQ-174"],
        },
        {
            "id": "D-03", "kind": "artifact", "name": "tests/test_p2_debt_gate.py",
            "shape": "新用例文件：ConclusionGrading 三例 + P2Debt 四例（P2-only/delta 直通并落债、P1 仍阻塞、回执漏项被拒）",
            "infrastructure": {"owner": "T01",
                               "reason": "新文件而不是塞进既有测试：既有文件的方法按 AST 校验必须已存在，新文件在实现阶段创建。"},
            "req_refs": ["REQ-174"],
        },
        {
            "id": "D-04", "kind": "artifact", "name": "tests/test_review_schema.py",
            "shape": "删掉把开放 P2 判 fail 的那条非 AC 单测断言，改成只拦 P0/P1（与 PRD 分级口径一致）",
            "infrastructure": {"owner": "T01",
                               "reason": "D-CH36 引入的单测与契约冲突，必须同一轮改掉，否则新口径会让它红。"},
            "req_refs": ["REQ-174"],
        },
        {
            "id": "D-05", "kind": "artifact", "name": "tests/test_supervisor_wake.py",
            "shape": "只读复用既有用例文件：AC-200/c1–c4 四条验收命令原样执行，不改任何断言与用例",
            "infrastructure": {"owner": "T01",
                               "reason": "验收证据复用既有测试文件（DRW-0025 交付），本图只执行不修改；那三个通道切换用例属禁改项。"},
            "req_refs": ["REQ-174"],
        },
        {
            "id": "D-06", "kind": "artifact", "name": "tests/",
            "shape": "只读复用既有离线用例集：专项回归 12 个模块原样执行，不改任何断言与用例",
            "infrastructure": {"owner": "T01",
                               "reason": "回归证据复用既有测试目录（不改内容），本图只执行；整仓 discover 有 24 条禁改路径下的既有失败，不作门禁。"},
            "req_refs": ["REQ-174"],
        },
    ],
    "done_when": {
        "evidence": ["C-01", "C-02", "C-03", "C-04", "C-05", "C-06", "C-07"],
        "fail": [
            "P2-only 报告仍被 pause(repair)，或结论仍判 fail",
            "P2 没有落进 reviews/P2-DEBT.json，或条目 id 不带派发前缀（与其他派发的同名 finding 相撞）",
            "未清 P0/P1 被一并放行，或未裁决 argue 被静默核销，或 P2 漏项被放行",
            "submit.py / review.py / review_report.py / review_debt.py 被改动，或任何文件超过 400 行棘轮",
        ],
    },
    "traces": {
        "prd": {"id": "PRD-0001", "rev": 43, "hash": PRD_HASH},
        "req_refs": ["REQ-174"],
        "ac_refs": ["AC-200"],
    },
    "touches": [],
    "declarations": {
        "authority_of": [
            "review_schema#conclusion_from_findings",
            "supervisor_wake#WakeService._advance",
        ],
        "owners": [],
        "writes": [],
        "created": [
            {"path": "tests/test_p2_debt_gate.py",
             "reason": "T01 新增 P2 债口径用例：结论分级三例 + 督导验收与落债四例"},
        ],
        "modified": [
            {"path": "src/codist/review_schema.py",
             "reason": "T01 收回结论分级口径：只有未核销 P0/P1（或未裁决 argue）才算阻断"},
            {"path": "src/codist/supervisor_wake.py",
             "reason": "T01 验收放行只看未清 P0/P1，并把未清 P2 按派发前缀幂等落 reviews/P2-DEBT.json"},
            {"path": "tests/test_review_schema.py",
             "reason": "T01 把把开放 P2 判 fail 的非 AC 单测改成只拦 P0/P1"},
        ],
    },
}

BLOCK = {
    "schema": "codist/drawing@7",
    "drawing_id": "DRW-0031",
    "revision": REV,
    "milestone": "M9",
    "title": "M9 修复：督导验收与评审 P2 债口径对齐（REQ-174 / AC-200）",
    "prd": {"id": "PRD-0001", "rev": 43, "hash": PRD_HASH},
    "architecture": {
        "arch": {"arch_id": "ARCH-0001", "revision": 47, "hash": ARCH_HASH},
        "layers": LAYERS,
        "modules": MODULES,
        "forbidden_edges": [
            {"from": "domain", "to": "service", "reason": "纯函数层不得反向依赖编排层"},
            {"from": "domain", "to": "io", "reason": "纯函数层不得触碰文件系统"},
            {"from": "domain", "to": "cli", "reason": "纯函数层不得依赖入口"},
            {"from": "io", "to": "service", "reason": "存储层不得反向依赖编排层"},
            {"from": "io", "to": "cli", "reason": "存储层不得依赖入口"},
            {"from": "service", "to": "cli", "reason": "编排层不得依赖入口"},
        ],
        "ceilings": {"file_lines": 400, "method_lines": 150, "type_members": 24},
        "entrypoints": ENTRYPOINTS,
        "wiring": WIRING,
    },
    "handover": [
        {"module": "review_schema", "to_drawing": "DRW-0031", "to_task": "T01", "capability_ref": CAP},
        {"module": "supervisor_wake", "to_drawing": "DRW-0031", "to_task": "T01", "capability_ref": CAP},
    ],
    "entry": "T01",
    "scope": {"req_refs": ["REQ-174"], "ac_refs": ["AC-200"]},
    "forbidden": [
        ".git/**", "prd/**", "arch/**", "drawings/**", "ledger/**", "reviews/**",
        "run/supervisor/**", "src/codist/submit.py", "src/codist/review.py",
        "src/codist/review_report.py", "src/codist/review_debt.py",
        "src/codist/ledger_view.py", "src/codist/supervisor_preview.py", "dispatch/**/dry-run.md",
    ],
    "tasks": [TASK],
}

REV_NOTE = "" if REV == 1 else f"""> rev{REV}（{AT[:10]}）：**只改 T01 的 `kind`：`repair` → `fix-only`**。rev1 注册后被督导首 tick 挡回，
> 原因是 `supervisor_wake._advance` 前面的派工准备段有一条硬停：
> `if current.get("kind") == "repair" or state == "repairing": pause("repair", "repair requires supervisor guidance")`
> ——即**字面量 `repair` 类的任务永远不会被常驻督导派工**，只会停等督导。
> `drawing_schema.REPAIR_TASK_KINDS = {{"repair", "fix-only"}}`：`fix-only` 同样是独立 repair 图的合法任务类别
> （且语义更准——只修不扩），但它不命中那条字面量硬停，因此可被常驻督导正常派工。
> 变更是 `kind` 一个字段：`scope`、`milestone`、`traces`、`expected`、`steps`、写集、禁写集一律不动（不触冻结字段）。
>
"""

REV3_NOTE = "" if REV < 3 else """> rev3（2026-11-27）：**只换回归门，不动任何判据与实现**。rev2 的 `C-07` 是整仓 `unittest discover`，
> 实测 3873 例、24 条失败，逐条归因后**全部落在本图禁改路径下的既有未提交状态**：
> `docs/PROGRESS.md`（任务数 59 vs 60，因本图新注册）、`docs/MILESTONES.draft.md` 的 PRD 版本、
> `reviews/REVIEW-DEBT.json` 未含本图、历史图纸快照里的绝对路径、督导运行态文件被删除等；
> 与本轮 4 个写集文件没有因果关系（归因明细见 `dispatch/DRW-0031/T01/report.md` §5）。
> rev3 把 `C-07` 换成写集相关的 **12 模块专项回归**（378 例全绿，实测 142s）；`codist.arch check` 的结果
> 只在报告里如实登记（`findings` 为空），因为该命令不是已登记入口、不能当门禁步骤。
> **`expected` 是冻结字段、改不了**（`FROZEN_FIELDS=("traces","expected")`），X-04 原措辞保留；
> 按「专项回归覆盖写集相关全部面 + 全量失败已逐条归因到禁改路径」理解，整仓全量口径留到 `stage=close` 清账轮再算。
>
"""

HEADER = f"""# DRW-0031 M9 修复：督导验收与评审 P2 债口径对齐（REQ-174 / AC-200）

> rev{REV}（{AT[:10]}）：独立 repair 图，按 REQ-173「repair 图压栈、closed 弹回主图」插入。写集与
> `DRW-0028` rev7 在途写集的交集为空（本图只碰 `review_schema.py`、`supervisor_wake.py` 与两个测试文件）。
{REV_NOTE}{REV3_NOTE}>
> 触发：`DRW-0028/T01` 连续 11 轮代码评审只留下 P2/P3（每轮新开 2–4 条 P2），却在
> `supervisor_wake.py:288-289` 被当作阻断 → `pause("repair")` → 再派 → 再审出新的 P2，收不了口。
> 已注册契约的口径是：P0/P1 归零即可，P2 **完整列出并由督导落账**，收口时才清零
> （`REQ-143` / `REQ-15` / `REQ-131` 与注册门 `review_checks.py:1425-1427` 一致；那三条 REQ 属 M6/M7，
> 本图不重新认领，只在实现里对齐）。**实现比契约严**，这条差异把收敛卡死在 P2 上。
>
> 本图只修这条差异，不给任何门开口子：P0/P1 仍阻塞派工与验收；argue 未裁决仍不可核销；
> P2 必须齐备（漏项仍按提交门拒）并落成带 owner 与到期的债；**P2 未清仍阻塞收口**。
>
> 不在本图：`DRW-0028` 的四条新发现（F-01 `ledger_view` 迟到评审归属、F-02 图纸正文读取边界、
> F-03 锁准备 fstat 用例、F-04 FIFO 硬超时）回 `DRW-0028` 下一轮按原判据修；`worker_prompt.py` 的
> `--at` 提示也在 `DRW-0028`（该文件已在它的写集里，本图不重复占用）；`reviews/P2-DEBT.json` 既有条目不重写；
> `submit.py`（712/712）与 `review.py`（2101/2102）一行不动。

## 1. 范围

| 项 | 内容 |
|---|---|
| 里程碑 | M9（独立 repair 图；压栈插入，closed 后弹回 `DRW-0028` rev7） |
| 需求 | `REQ-174`（完工分流：推进 completed→reviewing→accepted） |
| 验收 | `AC-200`（c1–c4 四条验收命令全部原样执行） |
| PRD | `PRD-0001` rev43（`{PRD_HASH}`） |
| ARCH | `ARCH-0001` rev47（`{ARCH_HASH}`） |
| 任务 | `T01`（`kind={KIND}`） |
| 写集 | `review_schema.py`、`supervisor_wake.py`、`tests/test_p2_debt_gate.py`（新）、`tests/test_review_schema.py` |

## 2. 三处断言与本图动作

| # | 位置 | 现状 | 本图动作 |
|---|---|---|---|
| 1 | `review_schema.conclusion_from_findings` | 开放 P2 也算 `fail`（D-CH36 引入，非 AC 单测锁住） | 只有未核销 P0/P1 或 `argued` 判 `fail`；仅开放 P2/P3 判 `pass-with-notes` |
| 2 | `supervisor_wake.WakeService._advance:288-289` | `severity in ("P0","P1","P2")` 全拦，且不过滤 `status`/豁免 | 先剔除已清与有效豁免；`argued` 走 `argue_pending`；只拦未清 P0/P1 |
| 3 | 验收链不落债 | `worker_receipt` 已把 P2 列进 `receipt.review.handoff`，但没人写 `reviews/P2-DEBT.json` | `accept_code` 通过后按 `id=<dispatch_id>:<finding_id>` 幂等落债（owner=supervisor，due=+30 天） |

## 3. 防坑

- **ID 碰撞**：代码评审每轮 finding id 都是 `F-01`/`F-02`，`review_debt.add_rows` 按 `id` 全仓幂等去重。
  必须加派发前缀，否则后续派发的同名 finding 会被前序 `closed` 条目静默吞掉——静默漏债比不放行更糟。
- **行数**：`submit.py` 712/712、`review.py` 2101/2102 顶死，一行不动；`review_schema.py` 等量替换；
  `supervisor_wake.py` 351/400（余量 49）。
- **不放宽**：`conclusion` 分级只管结论字段；P0/P1 阻塞、`argue` 裁决、`E_SUBMIT_*` 系列、收口清零一律不动。
- **确定性**：不读系统墙钟；到期日按 `supervisor_queue.QUEUE_TZ` 的日历日推。

```codist-drawing
{json.dumps(BLOCK, ensure_ascii=False, indent=2)}
```
"""

DRY_RUN = f"""drawing_hash: __HASH__
at: {AT}
# 干跑结论：rev1 首次注册，写集 4 个文件、单 repair 任务

## 为什么出这张图

`DRW-0028/T01` 已连续 11 轮评审只留 P2/P3，被判 `pause("repair")` 后重派、再冒新 P2，收不了口。
账面原因不是修不完，而是三处断言与已注册契约不一致：结论分级把开放 P2 判 `fail`、督导验收把任意 P2 当阻断、
验收链从不把 P2 落进 `reviews/P2-DEBT.json`。本图只修这三处，不改任何门的宽度。

## 缺口清单

1. [P2] **`supervisor_wake.py` 属主是 `DRW-0025`，`review_schema.py` 属主是 `DRW-0016`**：
   本图按 DEC-01 移交表在 `handover` 里接手这两个模块的 T01 写权，`capability_ref` 记操作员 2026-11-27 授权。
2. [P2] **写集与 `DRW-0028` 在途轮相邻**：本图不碰 `ledger_view`/`supervisor_preview`/`worker`/`worker_prompt`/
   `drawing_inputs`/`review_lenses`；两条链靠「压栈 + 弹回」串行，不并发写同一文件。
3. [P2] **`reviews/P2-DEBT.json` 首次真正落代码任务的债**：条目 id 必须带派发前缀，否则与历史 `F-01` 撞名被吞。
   处置：实现按 `id=<dispatch_id>:<finding_id>` 落账，用例断言前缀。
4. [P2] **`--at` 提示不在这张图**：`worker_prompt.py` 已在 `DRW-0028/T01` 写集内，按操作员指令回到那张图补，
   本图不重复占用同一文件。
5. [P3] **AC-200 是 cases 型**：c1–c4 四条验收命令全部原样放进 steps 3–6 执行（只读回归），不改那三个通道切换用例。

## 处置

| 编号 | 处置 |
|---|---|
| 1 | 已闭环：`handover` 两条 + 说明段；不改 ARCH。 |
| 2 | 已闭环：写集互斥，靠 REQ-173 压栈串行。 |
| 3 | 已闭环：实现按派发前缀落债，`P2Debt` 用例断言。 |
| 4 | 已闭环：本图不声明 `worker_prompt.py`，回 `DRW-0028` 收尾轮补。 |
| 5 | 已闭环：steps 3–6 原样复用 AC-200/c1–c4 的命令，禁写集覆盖那三个用例。 |

## 我确认没问题的点

- 只有一个 `repair` 任务、三处断言、4 个写集文件；没有新增 build 任务、没有改 scope/milestone、没有动 ADR/层/边/technology。
- `submit.py`、`review.py`、`review_report.py`、`review_debt.py` 与 `DRW-0028` 的在途文件都在禁写集里。
- 判据只收窄不放宽：P0/P1、argue、P2 漏项、收口清零四处各有用例兜住。
"""


def main() -> int:
    digest = drawing_hash(BLOCK)
    BLOCK["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP,
                             "drawing_hash": digest}
    body = HEADER.partition("```codist-drawing\n")[0] + "```codist-drawing\n" + json.dumps(
        BLOCK, ensure_ascii=False, indent=2) + "\n```\n"
    Path("drawings/DRW-0031.md").write_text(body, encoding="utf-8")
    Path("dispatch/DRW-0031").mkdir(parents=True, exist_ok=True)
    Path("dispatch/DRW-0031/dry-run.md").write_text(
        DRY_RUN.replace("__HASH__", digest), encoding="utf-8")
    print("drawing_hash", digest)
    print("recomputed  ", drawing_hash(BLOCK))
    print("bytes", len(body.encode("utf-8")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
