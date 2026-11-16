# FIX-P2A 收据（receipt）

- 回执：`dispatch/FIX-P2A/report.md`（首行 `STATUS: done`）
- 合同：`dispatch/FIX-P2A/prompt.md`
- 评审：`codex-r1.md`、`codex-r2.md`、`codex-r3.md`
- 证据：`run/01-ac152.out` … `run/07-review-check-five.out`、`run/gates.log`

## 1. 改动文件与行（全部 `file:line`）

### 1.1 实现（src/）

| 文件 | 行 | 改动 |
|---|---|---|
| `src/codist/review_schema.py` | 1-26 | 文档口径：五类 + `code` 同 @2、不引入注册表 |
| 同上 | 48 | `TYPES = ("prd","arch","milestones","drawing","code")` |
| 同上 | 50-53 | `UNSUPPORTED_TYPE="custom"` 与 `TYPE_CHOICES` 保留字段位 |
| 同上 | 179 | `check_type` 对 `code` 放行、对 `custom`/未知/空仍明确拒 |
| 同上 | 329 | `ARTIFACT_KINDS` 加 `code` |
| 同上 | 338 | `CODE_ARTIFACT_NOTE`：code artifact = 代码评审对象（path+sha256，id 取 stem、rev=1、无注册表） |
| `src/codist/review_model.py` | 44-49 | `_KIND_BY_TYPE` 加 `code` |
| 同上 | 101-107 | `identify("code")`：id 取文件 stem、rev 固定 1 |
| 同上 | 184-186 | `previous_revisions("code") = []`（无注册版本轴 → baseline） |
| 同上 | 204-206 | `target_revision("code") = 1` |
| `src/codist/review_channel.py` | 32-38 | 文档：`code` 已是第五类，复用时仍要求 `review-reuse.json` 声明 |
| `src/codist/review_rubric.py` | 1-11 | 文档：四类**制品**题面；code 复用 @2，逐题题面归 M9 |
| `src/codist/review.py` | 207 | `check` 帮助文本加「与 @2 报告」 |
| 同上 | 1016-1092 | `command_check` 调 `_record_findings` + 新增 `_report_findings`；`_machine_document`/`_report_findings` 解析 `*.report.md` 的 @2 围栏并逐字段校验；非法 type（custom/空/未知）不被类型过滤跳过 |
| 同上 | 1097-1148 | `_record_findings` 的 `@2 *.review.json` 分支走 `validate_report`；只有合法且不同的 type 才跳过 |
| 同上 | 1550-1557 | `waive --type code` 明确拒（`E_FIELD_OUT_OF_RANGE`：code 没有可豁免的注册版本） |
| `src/codist/prd_revision.py` | 1-18 | 文档：已收口图不追溯的两种收口事实与 `scan_report` |
| 同上 | 44-51 | 新增 `DRAWING_CLOSED_EVENT` / `DRAWING_REOPENED_EVENT` |
| 同上 | 244-254 | `_ledger_events`：只读事件，读不到按空表 fail-closed |
| 同上 | 256-266 | `_closed_milestone_ids` |
| 同上 | 268-295 | `_registered_prd_pin`：`drawing.validated` 精确命中时的注册 prd pin |
| 同上 | 297-338 | `_drawing_closed_source`：显式 `drawing.closed`（精确 id/rev/hash 且无后置 reopen）或所属 `milestone.closed` |
| 同上 | 340-363 | `_historical_record`：`historical` 段的机器记录 |
| 同上 | 365-455 | `_stale_verdict`：求交 + 收口豁免；豁免条件 = 注册 pin 逐项相等 + 收口事实 |
| 同上 | 463-478 | `stale_drawings` 共用同一判据（收口图不报） |
| 同上 | 480-511 | `scan_report`：`findings` / `gaps` / `stale_drawings` / `historical` |
| 同上 | 1462-1470 | `scan_findings` 改为 `scan_report()["findings"]` |
| 同上 | 1472-1488 | `_print_historical` |
| 同上 | 1511-1512, 1535-1552 | `scan --json` 与 exit 0/2 |

### 1.2 新测试

| 文件 | 行 | 内容 |
|---|---|---|
| `tests/test_worker_contract.py` | 117-364 | `class ReviewEntry`：`test_c1`(118) / `test_c2`(141) / `test_c3`(237) / `test_c4`(258) / `test_c5`(282) |
| 同上 | 366-380 | `class CodeTypeBoundary`：`waive --type code` 的回归 |
| `tests/test_prd_revision_closed.py` | 92-163 | 收口不追溯 5 条 + 人读输出 1 条：未收口照报、milestone 收口、显式 drawing.closed、收口 hash 不符、pin 被改写 |
| `tests/fixtures/review/code/reviews/CODE-9901.rev1.review.json` | 1-20 | code 类型 `review check` 夹具（新文件） |

### 1.3 旧测试同步（未删除、未 skip）

| 文件 | 行 | 改动 |
|---|---|---|
| `tests/test_m6_review.py` | 7, 64-96 | c1 的 `check_type("code")` 由“拒”改“放行”；c2 的四类改五类（含 code）；旧 `ReviewEntry` 保留 |
| `tests/test_contract_e2e.py` | 238-268 | EP-02 由 exit 2 / `E_PRD_HASH_MISMATCH` 改为 exit 0 / `pass` + `historical: 6`；其余七个入口不变 |
| `tests/test_capability_claim_binding.py` | 36-54 | 真实清单 390→391，注释记录新增 `--json` |
| `tests/test_code_capability_trace.py` | 44 | 冻结基线摘要换成 391 条的摘要 |
| `tests/review/main/probe.py` | 68-69 | 历史 red 探针的类型列表四类→五类（仍 `self.fail`） |

### 1.4 文档 / 能力基线 / skill

| 文件 | 行 | 改动 |
|---|---|---|
| `docs/capability-baseline.json` | 1026-1031 | 新增 `cli:codist.prd_revision#opt:--json`，`claimed_by: AC-54` |
| 同上 | 2743 | `ratchet.total` 390→391 |
| `docs/M6-REVIEW-REQUIREMENTS.md` | 52 | M6 入口五类（code 复用 @2，代码评审流程归 M8/M9） |
| 同上 | 125 | 三轴表 type 改五类，`custom` 注明运行时拒 |
| 同上 | 134 | type 闭集五类 |
| 同上 | 920 | 附录 C 的“类型闭集”主题改五类 |
| `skills/codist-flow/SKILL.md` | 283-301 | 新增「评审入口 `codist.review`」：七子命令、五类、code 语义、`waive` 只对四类制品、七条可解析命令 |
| `skills/codist-review/SKILL.md` | 21-24 | `review check` 现在也校验 `@2` 机器面 |

### 1.5 本轮产物

`dispatch/FIX-P2A/`：`review-task-r1.md`、`codex-r1.md`、`review-task-r2.md`、
`codex-r2.md`、`review-task-r3.md`、`codex-r3.md`、`report.md`、`receipt.md`。
`run/`：01、02、03、03b、03c、04、05、05b、06、07、`gates.log`、`00-baseline-*`。

## 2. AC-152 实测

| case | 命令/入口 | 结果 |
|---|---|---|
| c1 | `review check/run --type custom`；`check_type` | exit 2，`E_FIELD_OUT_OF_RANGE`，含「不支持」；`custom` 不在 `TYPES`、仍在 `TYPE_CHOICES` |
| c2 | `check_type` × 5；`validate_report` × 5；`review check` × 5 | 全 0；`run/01` 的 `test_c2` ok；非法 type 两条 CLI 反例（`custom`/空）exit 2；未知值与 custom 走同一 `is_supported_type` 分支 |
| c3 | `check_write_target(sub,"artifact")` × 7；CLI `run --report <artifact>` | 7 条全 `E_CAPABILITY`；CLI exit 2、制品字节不变 |
| c4 | `doctor.skill_commands(SKILL.md)` + `review.build_parser()` + `doctor._command_problem` | 七个子命令全存在且可解析；集合等于 `SUBCOMMANDS` |
| c5 | code @2 正例；缺 `mode`/`stage`/`coverage`/`pins`；`review run --type code` | 正例 `validate_report=[]`、`review check=0`、run 落盘仍是 @2；四类缺口全 exit 2 |

`run/01-ac152.out`：`Ran 5 tests ... OK`（另 `CodeTypeBoundary` 1 条在 `test_worker_contract` 全模块里）。
`run/02-stale-exit.out`：`Ran 6 tests ... OK`。

## 3. scan 的 6 张图处置

`run/03-scan-real.out` exit **0**；`run/03b-scan-real-json.out`：
`findings=0`、`gaps=0`、`stale_drawings=0`、`historical=[DRW-0001, DRW-0002, DRW-0011,
DRW-0015, DRW-0016, DRW-0019]`。

真实账本的收口事实是 `milestone.closed`（M1/M3/M5/M6），`drawing.closed` 为 0 条
（`run/03c-closure-facts.out`）；实现同时支持显式 `drawing.closed`（`tests/test_prd_revision_closed.py:121`）
与 `milestone.closed`（同文件 `:105`），并把取舍写进 `report.md`。
未收口 / 收口 hash 不符 / pin 被改写三条反例仍 exit 2（`:93,132,144`）。
三个夹具退出码：stale=2、early=2、unknown=2、close-bootstrap=0（未改）。

## 4. 测试计数

| 命令 | 结果 |
|---|---|
| `run/04-unittest-all.out` | **2953 tests, failures=1, errors=0** |
| 唯一红 | `tests.test_t12fix2_write_isolation.MilestoneCheckOnCopyTest.test_m6_check_adds_no_prd_resigned_to_copy_ledger` |
| 原因 | `reviews/P2-DEBT.json` 未关闭的 P2 债（含 `GAP-AC152-C5` / `GAP-PRD-STALE-CLOSED`）→ `E_MILESTONE_NOT_READY`；按硬规矩 6 由督导关，worker 不改 |
| 改动前基线 | `run/00-baseline-unittest-all.out`：2941 tests，同一条也是唯一红 |
| 新增测试 | AC-152 5 条 + 收口 6 条 + waive 1 条 = 12 条；旧测试 0 删除 |

## 5. 评审计数（与落盘文件逐条对应）

| 轮 | 文件 | P0 | P1 | P2 | P3 |
|---|---|---|---|---|---|
| r1 | `codex-r1.md` | 0 | 1 | 1 | 1 |
| r2 | `codex-r2.md` | 0 | 0 | 1 | 0 |
| r3 | `codex-r3.md` | 0 | 0 | 0 | 1 |

r1 P1/P2/P3 全修；r2 P2 修（非法 type 过滤）；r3 只剩 1 条 P3（`run/07` 无 gate 行），
按题面「P3 记录」保留、不阻塞。最终 **P0/P1/P2 = 0/0/0**。

## 6. 明确没碰的目录与「没 Git」

- 没碰：`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`（`reviews/P2-DEBT.json` 也没动）。
- 没改任何已注册产物、没手改账本/REGISTRY/图纸机器块。
- **没 Git**：没有 commit / add / reset / checkout / clean。
- 只写了：`src/codist/review*.py`、`src/codist/prd_revision.py`、
  `tests/test_worker_contract.py`、`tests/test_prd_revision_closed.py`、同步的
  `tests/`、`docs/`、`skills/` 文案与 `dispatch/FIX-P2A/`、`run/` 证据。

## 7. 已知边界 / 需要督导处置

1. `reviews/P2-DEBT.json` 里 `GAP-AC152-C5` 与 `GAP-PRD-STALE-CLOSED` 仍是 `open`；
   本轮只交证据，关债归督导。关债后 `test_t12fix2_write_isolation` 那条应转绿。
2. 题面证据 05 `py -m codist.prd check` 缺 `file` 位置参数，按原样执行 exit 2；
   真实 PRD 门在 `run/05b-prd-check-prd.out`（exit 0）。`gates.log` 有 `ANNOTATION`。
3. `run/00-baseline-unittest-all.out` 是改动前基线；`run/03c`、`run/07` 是辅助证据，
   非 01–06 验收项。
4. r2 评审者自述误跑过一次只读 `git status`；那是评审进程行为，不是本 worker 的写操作。
