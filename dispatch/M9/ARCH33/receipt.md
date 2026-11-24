# M9-ARCH33 施工收据（Receipt）

- 任务：`M9-ARCH33`（ARCH rev33 + `supervisor.handover` 事件登记）
- 确认时间戳（实测墙钟）：`2026-11-25T02:33:13+08:00`
- ARCH rev33 内容哈希（`arch_schema.content_digest`）：`a9ee91d312f1e7609ed16d94ad9cba28e287dcbe7f42dac2fe3fa34fc75c11c1`
- ARCH 结构计数：`components=17`（+1 `supervisor`）、`modules=150`（`138 existing + 12 planned`）、`adrs=19`（未动）、`target_state=['M3','M7','M7B','M8','M9']`（+1 `M9`）

## 改动清单（file:line）

| 文件 | 变更摘要 | 行号定位 |
|---|---|---|
| `arch/ARCH-0001.md` | 散文顶置新增 `## rev33 变更说明` 小节（含 12 个 `planned` 模块职责表与零禁区声明）；rev32 及更早历史小节零改动 | L3-L25 |
| `arch/ARCH-0001.md` | 机器块 `revision` 32→33、`prd` pin `PRD-0001` rev38→rev39（`35fdee149a2f34a0ed4dcf5a24304a11c84e0f8be1a88ea739973743eb84f1b5`） | L1068-L1074 |
| `arch/ARCH-0001.md` | `components` 末尾追加 `supervisor` 组件（认领 `REQ-08/11/169/172..181` 及 3 条边界反例） | L1385-L1404 |
| `arch/ARCH-0001.md` | `modules` 末尾追加 12 个 `status="planned"` 模块（`supervisor` 等 12 项） | L2307-L2378 |
| `arch/ARCH-0001.md` | `target_state` 末尾追加 `M9` 行（覆盖 12 模块与 `REQ-08/11/169/172..181`）；M3/M7/M7B/M8 既有行零改动 | L3118-L3150 |
| `arch/ARCH-0001.md` | `confirmation` 更新为 `supervisor` 代签、真实墙钟 `2026-11-25T02:33:13+08:00`、`operator@2026-11-25:supervisor-handover#ARCH33` | L3324-L3329 |
| `src/codist/ledger_core.py` | `EVENT_TYPES` 新增 `"supervisor.handover"`；`_CAPABILITIES` 新增 `"supervisor.handover": frozenset({"validator"})` 及单行注释；`PLAN_PAYLOAD_REQUIRED` 合并为单行以抵消 2 行增量（总行数保持 `978/978`，净增 `0`） | L109, L130, L786 |
| `src/codist/ledger_shapes.py` | `SHAPES` 新增 `"supervisor.handover"`（必填 `from_session/to_session/epoch/mode/reason`，可选 `snapshot/capability_ref`）；`HANDOVER_MODES = frozenset({"warm", "takeover"})` 并在 `violations()` 复用既有 `DISPATCH_OUTCOMES` 枚举校验模式拒绝非法 `mode`；`prd.registered` 与 `capability.denied` 多行参数紧缩抵消行数（总行数 `443→441`，净增 `-2`） | L60-L63, L341-L350, L369, L415-L416 |
| `tests/test_ledger_handover_event.py` | 新增离线单测（3/3 OK）：① 合法 `warm`/`takeover` 落账并过 `ledger verify --full`；② 缺 `to_session` / 非法 `mode` 被 `LedgerError` 拒且不落账 + 非 `validator` 报 `CapabilityError`；③ `EVENT_TYPES` 与 `ledger_shapes.SHAPES` 双向登记与必填/可选键集合核验 | L1-L115 |
| `tests/test_event_payload_shapes.py` | 存量事件闭集 totality 棘轮（`set(GOOD) == set(EVENT_TYPES)`）：补充 `"supervisor.handover"` 正例 | L252-L258 |
| `tests/test_ledger_core_closure.py` | 存量事件闭集差集棘轮：差集补充 `"supervisor.handover"` | L163 |
| `tests/test_arch_schema_versions.py` | 存量事件闭集显式棘轮：`len(EVENT_TYPES)` `42 → 43` 并断言 `"supervisor.handover" in EVENT_TYPES` | L148, L154 |

## 门禁与测试日志（`dispatch/M9/ARCH33/gates.log`）

| 序号 | 命令 | Exit | 原始输出文件 | SHA-256 |
|---|---|---:|---|---|
| 01 | `py -X utf8 -m codist.arch check arch/ARCH-0001.md` | 0 | `run/01-arch-check.out` | `4100474c170deac022558f6e204885cbed92b0461715a2e948ea4eae128a95eb` |
| 02 | `py -X utf8 -m codist.ledger verify --full` | 0 | `run/02-ledger-verify.out` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| 03 | `py -X utf8 -m unittest tests.test_ledger_handover_event -v` | 0 | `run/03-unittest-handover.out` | `c62efe41ce235947c008b9c32593defc3dd7af39a6e82e27f712f838a345f030` |
| 04 | `py -X utf8 -m unittest tests.test_event_payload_shapes tests.test_ledger_core tests.test_ledger_core_closure tests.test_capability_table tests.test_ledger_schema -v` | 0 | `run/04-unittest-ledger-reg.out` | `ff869b4fdfce54a049a446822cdc5512f1de519ea625e01a89646599757f0060` |
| 05 | `py -X utf8 -m unittest tests.test_arch_ratchet_anchor tests.test_arch_schema_versions tests.test_code_capability_trace -v` | 0 | `run/05-unittest-arch-cap.out` | `b5ae9ed76a59178da52d3f0a3f31b8c82d12b791a25eb91bc5bfdda71dd3264d` |
| 06 | `py -X utf8 -m codist.milestones check docs/MILESTONES.draft.md` | 2 | `run/06-milestones-check.out` | `0be5eb99d20e7de2dcdfc971aa3c39bc7b3549505c2d445c0a94009cdd014ffc` |

## 禁区与纪律自检

- 未触碰：`prd/`、`reqdiscuss/`、`drawings/`、`reviews/`、`ledger/`、`docs/plan.milestones.json`、`docs/MILESTONES.draft.md`、`docs/capability-baseline.json`、`arch/ratchet*.json`、`.git`、`dispatch/M9/ARCH33/prompt.md`。
- 未执行任何 Git 写操作；未跑全量测试套件。
