"""从 DRW-0044 的架构基线生成 DRW-0045 rev1 草稿：worker 发起、宿主执行的评审桥（REQ-151）。"""

import json
from pathlib import Path

TEMPLATE = Path("drawings/DRW-0044.md")
OUT = Path("dispatch/M9/DRAW-0045/DRW-0045.draft.md")
FENCE = "```" + "codist-drawing"


def block_of(path: Path) -> dict:
    raw = path.read_text(encoding="utf-8")
    start = raw.index(FENCE) + len(FENCE)
    end = raw.index("```", start)
    return json.loads(raw[start:end])


base = block_of(TEMPLATE)

block = {
    "schema": base["schema"],
    "drawing_id": "DRW-0045",
    "revision": 1,
    "milestone": "M9",
    "title": "M9 修复：worker 发起、宿主执行的评审桥（REQ-151 / AC-176）",
    "prd": {"id": "PRD-0001", "rev": 44, "hash": "8d422767bc8d23f68a43e3a18b1a901d07df7921209721178cfbaf406d632ba7"},
    "architecture": {
        "arch": base["architecture"]["arch"],
        "layers": base["architecture"]["layers"],
        "modules": [
            {
                "id": "review_channel",
                "layer": "io",
                "path_prefix": "src/codist/review_channel.py",
                "responsibility": "评审通道选择、探针、执行与只读证明（含宿主执行会话）",
                "change_reason": "M9 修复（REQ-151 / AC-176）：新增 HostReview，把评审执行从 worker 沙箱内移到宿主，不改选组与探针语义",
            },
            {
                "id": "worker",
                "layer": "cli",
                "path_prefix": "src/codist/worker.py",
                "responsibility": "标准 worker 入口：路由、派发、执行窗口与终态事实",
                "change_reason": "M9 修复（REQ-151 / AC-176）：执行窗口内挂起 HostReview 会话（净增 0 行）",
            },
            {
                "id": "worker_prompt",
                "layer": "service",
                "path_prefix": "src/codist/worker_prompt.py",
                "responsibility": "worker 提示词与上下文拼装",
                "change_reason": "M9 修复（REQ-151 / AC-176）：自审段落改为请求/等待/回执三步（净增 ≤4 行）",
            },
        ],
        "forbidden_edges": base["architecture"]["forbidden_edges"],
        "ceilings": {"file_lines": 2200, "method_lines": 150, "type_members": 24},
        "entrypoints": [
            {
                "id": "EP-02",
                "kind": "cli",
                "created_by": "T01",
                "invoke": "{python} -m codist.arch check arch/ARCH-0001.md --root . --json",
                "auth": "none",
                "limits": {"timeout_s": 300},
                "e2e": {"cmd": "{python} -m codist.arch check arch/ARCH-0001.md --root . --json",
                        "expect_exit": 0},
            },
            {
                "id": "EP-01",
                "kind": "test",
                "created_by": "T01",
                "invoke": "{python} -m unittest tests.test_review_bridge",
                "auth": "none",
                "limits": {"timeout_s": 600},
                "e2e": {"cmd": "{python} -m unittest tests.test_review_bridge", "expect_exit": 0},
            }
        ],
        "wiring": [
            {
                "id": "W-01",
                "from": "entrypoint:EP-01",
                "to": "review_channel#HostReview",
                "negative_case": "请求缺少 task/dispatch_id/run_id/round，或 run_id 与当前执行不符、轮次超过配置上限、同一轮重复投递时，宿主一律拒绝执行（E_FIELD_OUT_OF_RANGE）且不启动评审进程、不产生 review 报告；超时只收尾并留下失败回执。",
                "e2e": {"cmd": "{python} -m unittest tests.test_review_bridge", "expect_exit": 0},
                "negative": {
                    "cmd": "{python} -m unittest tests.test_review_bridge.HostReview.test_bad_binding_rejected",
                    "expect_exit": 0,
                    "error_code": "E_FIELD_OUT_OF_RANGE",
                },
            },
            {
                "id": "W-03",
                "from": "entrypoint:EP-02",
                "to": "review_channel#HostReview",
                "negative_case": "宿主评审写入不得越过既有架构边界：worker/worker_prompt/review_channel 的依赖方向与行数棘轮被破坏时，arch check 必须非零退出。",
                "e2e": {"cmd": "{python} -m codist.arch check arch/ARCH-0001.md --root . --json", "expect_exit": 0},
                "negative": {"cmd": "{python} -m unittest tests.test_review_bridge", "expect_exit": 0,
                             "error_code": "E_FIELD_OUT_OF_RANGE"},
            },
            {
                "id": "W-02",
                "from": "entrypoint:EP-01",
                "to": "worker#execute_prepared",
                "negative_case": "worker 没有投递任何请求时，宿主一次评审进程都不启动；worker 写入请求时不得携带通道组、模型、rubric 或报告路径，否则该字段被忽略且执行侧仍按 agents.json 选组（AC-176/c1 不因新路径放宽）。",
                "e2e": {"cmd": "{python} -m unittest tests.test_review_bridge", "expect_exit": 0},
                "negative": {
                    "cmd": "{python} -m unittest tests.test_worker_contract.SelfReview.test_c1",
                    "expect_exit": 0,
                    "error_code": "E_CAPABILITY",
                },
            },
        ],
    },
    "entry": "T01",
    "handover": [
        {"module": "review_channel", "to_drawing": "DRW-0045", "to_task": "T01",
         "capability_ref": "operator@2026-11-29:review-bridge#DRW-0045-handover"},
        {"module": "worker", "to_drawing": "DRW-0045", "to_task": "T01",
         "capability_ref": "operator@2026-11-29:review-bridge#DRW-0045-handover"},
        {"module": "worker_prompt", "to_drawing": "DRW-0045", "to_task": "T01",
         "capability_ref": "operator@2026-11-29:review-bridge#DRW-0045-handover"},
    ],
    "scope": {"req_refs": ["REQ-182"], "ac_refs": ["AC-208"]},
    "forbidden": base["forbidden"],
    "tasks": [
        {
            "task_id": "T01",
            "title": "worker 发起、宿主执行：评审桥与请求/回执协议",
            "kind": "fix-only",
            "depends_on": [],
            "order_reason": (
                "评审桥是一条单链：worker 侧投递请求、宿主会话执行、结果按既有评审记录落地、worker 读结果继续。"
                "四处（请求协议、执行会话、提示词、回归）必须一次成型，拆开会让中间的半成品把 reviewer 通道"
                "误判成再次失败或让 worker 无限等待。"
            ),
            "prerequisite": [],
            "expected": [
                {
                    "id": "X-01",
                    "kind": "machine",
                    "run": "C-02",
                    "assert": (
                        "评审仍由 worker 触发、通道/模型/rubric 仍由 agents.json 决定：worker 侧只写 "
                        "task/dispatch_id/run_id/round，不接受组、模型、rubric 或报告路径；宿主在启动评审前"
                        "校验 run_id 与当前执行一致、轮次不超过 max_self_review_rounds，不匹配即拒且不启动进程。"
                    ),
                },
                {
                    "id": "X-02",
                    "kind": "machine",
                    "run": "C-02",
                    "assert": (
                        "报告仍只由 codist.review run 产出、只读、与制品哈希绑定：宿主执行的就是同一条命令"
                        "（同一 review 选组、同一 run_channel 探针、同一报告路径规则），worker 既不能指定报告"
                        "路径也不能改报告字节；AC-176/c2 的字节篡改拒收不因新路径放宽。"
                    ),
                },
                {
                    "id": "X-03",
                    "kind": "machine",
                    "run": "C-03",
                    "assert": (
                        "执行位置可证且可控：worker 沙箱内不启动评审进程（无请求则零调用）；一个 run 内的请求"
                        "数受配置轮次上限约束；单次执行有硬超时（默认 900 秒），超时与异常都以可区分回执收尾；"
                        "宿主会话退出时残留评审进程被杀，不留孤儿。"
                    ),
                },
                {
                    "id": "X-04",
                    "kind": "machine",
                    "run": "C-03",
                    "assert": (
                        "既有合同零回归：AC-176/c1–c4 用例零改动全绿；review run 的直接调用路径与记录形状不变；"
                        "新协议在 fake 通道下可离线跑通，不依赖网络、不读系统墙钟。"
                    ),
                },
            ],
            "deliverables": [
                {
                    "id": "D-01",
                    "kind": "artifact",
                    "name": "src/codist/review_channel.py",
                    "shape": (
                        "新增 HostReview：按当前 run 的任务目录扫描 review-request-<round>.json，校验绑定与轮次，"
                        "以宿主身份执行 codist.review run（同一选组/同一报告路径规则），写 review-result-<round>.json "
                        "回执；超时/异常/退出时收尾并杀残留；既有 probe/execute/fallback 语义一行不改；"
                        "文件净增不超过 ratchet 余量（当前 1351 行，上限 1415 行），超出先腾再增"
                    ),
                    "infrastructure": {
                        "owner": "review_channel",
                        "reason": "既有 io 模块；评审执行与通道选择同源，不新增第二套通道机制",
                    },
                    "req_refs": ["REQ-151"],
                },
                {
                    "id": "D-02",
                    "kind": "artifact",
                    "name": "src/codist/worker.py",
                    "shape": (
                        "execute_prepared 的执行窗口内挂起 HostReview 会话（进入/退出成对），不改变 worker 的"
                        "denylist 审计、终态判定与 receipt 生成；净增 0 行（import 并入既有 import 行、with 并入"
                        "既有 ThreadPoolExecutor 行），保持 ≤400 行"
                    ),
                    "infrastructure": {
                        "owner": "worker",
                        "reason": "既有 cli 入口；宿主评审会话必须与 worker 执行同生命周期",
                    },
                    "req_refs": ["REQ-151"],
                },
                {
                    "id": "D-03",
                    "kind": "artifact",
                    "name": "src/codist/worker_prompt.py",
                    "shape": (
                        "自审段落由「在轮内直接跑 review run」改为「写 review-request-<round>.json → 等 "
                        "reviews/<dispatch>.json 或 review-result-<round>.json → 读结论修复 → 下一轮」；写明请求"
                        "字段与路径、轮次上限、超时后按 propose 处理的出口；净增不超过 4 行，保持 ≤400 行"
                    ),
                    "infrastructure": {
                        "owner": "worker_prompt",
                        "reason": "既有 service 模块；提示词是 worker 的唯一行为说明",
                    },
                    "req_refs": ["REQ-151"],
                },
                {
                    "id": "D-04",
                    "kind": "artifact",
                    "name": "tests/test_review_bridge.py",
                    "shape": (
                        "新增离线用例（fake 通道）：正常一轮请求→报告落地→回执可读；绑定不符/轮次超限/重复轮次"
                        "一律拒且零进程；超时收尾写失败回执；会话退出后无残留进程；无请求时零调用"
                    ),
                    "infrastructure": {
                        "owner": "T01",
                        "reason": "新协议的第一份回归套件；必须离线可跑",
                    },
                    "req_refs": ["REQ-151"],
                },
                {
                    "id": "D-05",
                    "kind": "artifact",
                    "name": "tests/test_worker_contract.py",
                    "shape": "回归跑道：SelfReview 的 c1–c4 原样跑一遍，一行不改",
                    "infrastructure": {
                        "owner": "T01",
                        "reason": "只读复用；AC-176 的既有断言必须零回归",
                    },
                    "req_refs": ["REQ-151"],
                },
                {
                    "id": "D-06",
                    "kind": "artifact",
                    "name": "tests/test_review_run_path.py",
                    "shape": "回归跑道：review run 的直接调用路径与记录形状原样跑一遍，一行不改",
                    "infrastructure": {
                        "owner": "T01",
                        "reason": "只读复用；证明新路径没有改写既有命令语义",
                    },
                    "req_refs": ["REQ-151"],
                },
            ],
            "done_when": {
                "evidence": ["C-01", "C-02", "C-03", "C-04"],
                "fail": [
                    "worker 仍能在沙箱内自己起评审，或宿主执行时没校验 run_id/轮次/重复投递",
                    "worker 能指定通道组、模型、rubric 或报告路径，或报告不再由 codist.review run 产出",
                    "无请求仍启动评审、超时不收尾、退出留下残留评审进程，或 worker 无限等待",
                    "AC-176/c1–c4 或 review run 直接路径出现回归",
                    "改了本任务写集之外的文件，或把任一文件推过其行数上限",
                ],
            },
            "traces": {
                "prd": {"id": "PRD-0001", "rev": 44, "hash": "8d422767bc8d23f68a43e3a18b1a901d07df7921209721178cfbaf406d632ba7"},
                "req_refs": ["REQ-182"],
                "ac_refs": ["AC-208"],
            },
            "touches": [],
            "declarations": {
                "authority_of": ["review_channel#HostReview"],
                "owners": [],
                "writes": [],
                "created": [
                    {
                        "path": "tests/test_review_bridge.py",
                        "reason": "T01 新建评审桥离线测试：正常/绑定/轮次/超时/收尾五类",
                    }
                ],
                "modified": [
                    {
                        "path": "src/codist/review_channel.py",
                        "reason": "T01 新增 HostReview 请求校验、宿主执行与回执收尾",
                    },
                    {
                        "path": "src/codist/worker.py",
                        "reason": "T01 在执行窗口内挂起 HostReview 会话（净增 0 行）",
                    },
                    {
                        "path": "src/codist/worker_prompt.py",
                        "reason": "T01 自审段落改为请求/等待/回执三步（净增 ≤4 行）",
                    },
                    {
                        "path": "tests/test_review_channel.py",
                        "reason": "T01 只当回归跑道跑一遍，一行不改",
                    },
                    {
                        "path": "tests/test_worker_contract.py",
                        "reason": "T01 只当回归跑道跑一遍，一行不改",
                    },
                    {
                        "path": "tests/test_review_run_path.py",
                        "reason": "T01 只当回归跑道跑一遍，一行不改",
                    },
                ],
                "contracts": [{"name": "codist/drawing@7", "version": "7", "breaking": False}],
                "time": {
                    "clock": "用例注入固定时钟；宿主执行超时用注入时钟计算，不读墙钟",
                    "tz": "Asia/Shanghai",
                    "snapshot": "同一请求序列下回执、拒绝码与进程启动次数完全确定性",
                },
                "determinism": {
                    "sort_keys": True,
                    "clock": "注入时钟",
                    "input_hash": "请求与回执按 canonical 键序比较，轮次从文件名与字段双读",
                },
                "error_taxonomy": ["business_reject", "input_error", "system_fault"],
            },
            "must_not": [
                "不得放宽 P0/P1 门禁或把可重试错误洗成成功",
                "不得改 src/codist/supervisor_wake.py、src/codist/ledger_store.py、.codist/agents.json",
                "不得删除或弱化既有断言，只许新增用例",
                "不得改账本、图纸、评审记录或队列状态",
                "不得执行任何 Git 写操作，不得在测试里访问网络或依赖真实 reviewer 通道",
            ],
            "steps": [
                {
                    "n": 1,
                    "intent": "red",
                    "do": (
                        "先写 tests/test_review_bridge.py（只调用将新增的公共入口，不 mock 被测逻辑）：正常一轮、"
                        "绑定不符拒、轮次超限拒、重复轮次拒、超时收尾、退出无残留、无请求零调用。当前实现下必须失败。"
                    ),
                    "expect": "C-01 退出 1：失败信息点名 test_bad_binding_rejected（AC-208/c1）等断言；红证在首次改实现前采集。",
                    "run": {
                        "id": "C-01",
                        "cmd": "{python} -m unittest tests.test_review_bridge",
                        "expect_exit": 1,
                    },
                },
                {
                    "n": 2,
                    "intent": "green",
                    "do": (
                        "在 src/codist/review_channel.py 新增 HostReview（复用既有 review 选组/执行语义，只把"
                        "进程启动权移到宿主）；在 src/codist/worker.py 的执行窗口内挂起/退出该会话（净增 0 行）；"
                        "在 src/codist/worker_prompt.py 改写自审段落为请求/等待/回执三步并写明轮次与超时出口。"
                    ),
                    "expect": "C-02 退出 0：EP-01 全绿，请求→报告→回执闭环（AC-208/c1、c2、c3、c4），拒绝分支零进程。",
                    "run": {
                        "id": "C-02",
                        "cmd": "{python} -m unittest tests.test_review_bridge",
                        "expect_exit": 0,
                    },
                },
                {
                    "n": 3,
                    "intent": "green",
                    "do": (
                        "原样执行 AC-176 的既有 SelfReview 用例、review run 的直接路径回归与评审通道回归，"
                        "证明新路径没有放宽独立性/只读/哈希绑定，也没有改写既有命令语义。"
                    ),
                    "expect": "C-03 退出 0：AC-176/c1–c4 与既有评审路径零改动全绿（AC-208/c4 的回归面同时成立）。",
                    "run": {
                        "id": "C-03",
                        "cmd": "{python} -m unittest tests.test_worker_contract tests.test_review_run_path",
                        "expect_exit": 0,
                    },
                },
                {
                    "n": 4,
                    "intent": "green",
                    "do": "跑架构检查，确认 worker/worker_prompt/review_channel 的依赖方向与行数棘轮未被破坏。",
                    "expect": "C-04 退出 0：arch check findings=[]（AC-208/c3 的收尾不越过架构边界）。",
                    "run": {
                        "id": "C-04",
                        "cmd": "{python} -m codist.arch check arch/ARCH-0001.md --root . --json",
                        "expect_exit": 0,
                    },
                },
            ],
        }
    ],
}

prose = """# DRW-0045 M9 修复：worker 发起、宿主执行的评审桥（REQ-151 / AC-176）

> rev1：M9 收口班的通道修复图。它只做一件事：把「自评审」的执行位置从 worker 沙箱内移到宿主。
>
> 起因（实测）：codex worker 的 `--sandbox workspace-write` 约束所有子进程——嵌套 codex 无网络
> （`Responses WebSocket stage=Tls`），且 `CODEX_HOME` 在工作区外不可写；`network_access=true` 与
> 工作区内 `CODEX_HOME` 都验证不足以跑通（后者还会把认证暴露给 worker）。独立调查 worker 的结论是：
> 评审必须由宿主执行，worker 只保留「触发」这一步。
>
> 本图的做法：worker 按提示词写 `dispatch/<TASK>/review-request-<round>.json`（只含 task / dispatch_id /
> run_id / round），宿主在 worker 执行窗口内扫描并执行既有的 `codist.review run`，结果仍落
> `reviews/<dispatch>.json`，worker 读结果继续修。通道、模型、rubric 仍由 `agents.json` 决定，
> 报告仍只读并与哈希绑定——REQ-151 的边界一条不少。
>
> 不做的事：不动 `supervisor_wake.py`、`ledger_store.py`、`.codist/agents.json`；不加新模块（避免改
> ARCH 的模块/边）；不改账本、图纸、评审记录；不做 Git 写操作。
>
> 通用性：请求协议只带 `type` 的缺省值 `code`；M10 把 `type=prd|arch|drawing|milestones` 接进同一个
> 执行器时，复用同一份请求/回执与同一份宿主会话，不再新增第二套传输。

## 1. 范围

| 项 | 内容 |
|---|---|
| 里程碑 | M9（单任务修复图） |
| 需求 | `REQ-151`（自评审由 worker 触发、通道/模型/rubric 由配置决定、报告只读绑定哈希） |
| 验收 | `AC-176`（c1 worker 选组拒、c2 改报告拒、c3 哈希绑定、c4 waive 拒） |
| PRD | `PRD-0001` rev43（`72944783618d535635e1f70ce3176d233016b135c2768650fa006bee66271181`） |
| ARCH | `ARCH-0001` rev47（`68f57278cd69a580ef2f7a9e4f8d4ee08c92566a74f4848c07a6b7f2cc5dbd34`） |
| 任务 | `T01`（`kind=fix-only`，单任务） |
| 写集 | `src/codist/review_channel.py`、`src/codist/worker.py`、`src/codist/worker_prompt.py` + 3 个测试文件 |

## 2. 判据（要达成的性质）

1. **触发与执行分离**：worker 只投递绑定请求；执行、选组、探针、报告落盘都在宿主，worker 无法指定组。
2. **证据不降级**：报告仍是 `codist.review run` 的产物（同一 `run_channel` 探针、同一路径规则），
   AC-176 的字节篡改与 waive 拒收一条不放宽。
3. **可控**：请求受 run_id/轮次/重复投递约束；单次执行有硬超时；会话退出杀残留，不留孤儿进程。
4. **不回归**：AC-176 c1–c4 与 `review run` 直接路径零改动全绿；新路径可离线复跑。

"""

footer = """
## 3. 缺口清单

1. [P2] **行数棘轮**：`review_channel.py` 当前 1351 行、上限 1415 行（余 64）；`worker.py` 399/400；
   `worker_prompt.py` 396/400。先腾再增，不许为腾行删判据。
2. [P2] **不新增模块**：为不改 ARCH 模块/边，执行器落在既有 `review_channel`（io）里；若实现中它超限，
   必须停下来 `propose`，不许偷偷加模块或改 ARCH。
3. [P2] **离线可证**：所有用例走 fake 通道，不访问网络、不依赖真实 reviewer；超时用注入时钟。
4. [P2] **M10 接口**：请求里预留 `type` 字段（缺省 `code`），M10 接文档类型时不改协议形状。

## 4. 处置

| 编号 | 处置 |
|---|---|
| 1 | 写进 `D-01`–`D-03`、`must_not` 与 `done_when.fail`；红证/绿证都跑真实行数检查。 |
| 2 | 写进 `must_not`；越界即 `propose`，不自行扩写集。 |
| 3 | `D-04` 与 `X-04` 明确 fake 通道与注入时钟。 |
| 4 | `X-01` 与 `D-01` 写明请求字段；`type` 缺省 `code`。 |

## 5. 我确认没问题的点

- 只有一个 `fix-only` 任务、三个实现文件；没有新增 build 任务、没有改 scope/milestone、没有动 ADR/层/边。
- `supervisor_wake.py`、`ledger_store.py`、`.codist/agents.json` 在禁改清单里；回归跑道一行不改。
- 判据只收紧：执行位置变化不改变选组、探针、报告路径与独立性判定。
"""

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(prose + "```codist-drawing\n" + json.dumps(block, ensure_ascii=False, indent=2) + "\n```\n" + footer,
               encoding="utf-8", newline="\n")
print("wrote", OUT, "task", block["tasks"][0]["task_id"])
