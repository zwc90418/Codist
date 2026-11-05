# B4 报告：DRW-0012 变更与依赖（amend / 冻结 / scope / 跨图 / skip-resume）

## 结论

- 图纸 `drawings/DRW-0012.md` rev1 的 T01–T06 已按机器块落地；`check --stage full` 退出 0。
- 验收套件：`py -m unittest tests.test_task_freeze tests.test_scope_change_log
  tests.test_multi_drawing tests.test_drawing_amend tests.test_skip_resume` → **93 tests /
  exit 0**（含 T06 的 `tests.test_change_dependency_e2e` 7 条）。
- 全量：`py -m unittest discover -s tests` → **1797 tests**，1 failed，唯一红点是
  `tests.test_code_capability_trace.BaselineMatchesEnumerationTest`（能力基线按派工硬约束
  不归施工会话改，新增清单见 §5）。
- codex 只读复核 5 轮：第 1 轮 6 P1 / 3 P2 全部修复；第 2 轮 7 已修 2 部分修；
  第 3 轮新发现 DFS 环判定漏检/误报（P1 + P2）；第 4 轮判定 P0=0/P1=0、仅剩 1 项 P2
  （自环在已有多节点 SCC 内重复报告）；第 5 轮复核该 P2 的修复。
- 真账本 `ledger/current.jsonl` 与全部已注册图纸/产物一个字节没动（中途一次误写已用
  `git checkout -- ledger/current.jsonl` 复原，HEAD 缓存重建；见 §7）。

## 1. 交付物

| 项 | 位置 |
|---|---|
| T01 冻结 | `drawing_schema.accepted_freeze`、`drawing_registry.prior_revision`、`drawing.revision_delta`、`tests/test_task_freeze.py`（15）、`tests/fixtures/task-freeze/` |
| T02 scope + removed_refs | `drawing_schema.scope_delta` / `_check_scope_change`、`drawing.amend --reason scope`、`ledger_core` 可选键、`tests/test_scope_change_log.py`（16）、`tests/fixtures/scope-change/` |
| T03 跨图依赖 | `drawing_schema.dependency_ref`、`drawing_graph.check_cross_dependency`、`drawing.load_cross_drawings`、`tests/test_multi_drawing.py`（11）、`tests/fixtures/multi-drawing/` |
| T04 amend | `drawing.amend` / `amend_file` / `_amend_commit`、`drawing_schema.amend_delta`、`tests/test_drawing_amend.py`（20）、`tests/fixtures/amend-cycle/` |
| T05 skip/resume | `plan_model.fold_skips` / `resolve_dependency` / `ready_tasks`、`drawing_graph.check_skipped_dependency`、`ledger_core` 事件闭集 35→36（新增 `task.resumed`）、`tests/test_skip_resume.py`（31）、`tests/fixtures/skip-resume/` |
| T06 收据 | `dispatch/DRW-0012/T06/receipt.md`、`tests/test_change_dependency_e2e.py`（7） |
| 码表 | `drawing_codes.py` + `docs/DRAWING-CODES.md` §8.18（五个新 block 码） |
| 夹具生成器 | `dispatch/M3/B4/build-fixtures.py`（与 `tests/change_support.py` 同源，可复跑） |

## 2. 命令与 exit code

| 命令 | exit | 说明 |
|---|---|---|
| `py -m unittest tests.test_task_freeze tests.test_scope_change_log tests.test_multi_drawing tests.test_drawing_amend tests.test_skip_resume` | 0 | 93 tests（+ T06 7 = 100） |
| `py -m unittest tests.test_change_dependency_e2e` | 0 | C-01 集成链 + 五个入口 e2e |
| `py -m codist.drawing check --stage full drawings/DRW-0012.md --root F:\codist` | 0 | pass |
| `py -m codist.drawing amend tests/fixtures/amend-cycle/drawings/DRW-9002.md --reason repair --of 1 --root tests/fixtures/amend-cycle` | 0 | C-02 |
| `py -m codist.drawing check --stage list dispatch/M3/B1b/DRW-0012.candidate.md --root .` | 0 | C-03 |
| `py -m codist.drawing close tests/fixtures/close-cycle/drawings/DRW-9001.md --reason e2e --capability-ref e2e --root tests/fixtures/close-cycle` | 0 | C-04 |
| `py -m codist.drawing reopen tests/fixtures/close-cycle/drawings/DRW-9001.md --reason e2e --approved-by operator --capability-ref e2e --scope T01 --root tests/fixtures/close-cycle` | 0 | C-05 |
| `py -m codist.drawing amend tests/fixtures/scope-change/drawings/DRW-9004.md --reason scope --of 1 --root tests/fixtures/scope-change` | 0 | C-06 |
| `py -m codist.drawing amend .../bad-out-of-scope/... --reason repair --of 1` | 2 | `E_AMEND_OUT_OF_SCOPE` |
| `py -m codist.drawing amend .../bad-of/... --of 9` | 2 | `E_REVISION_NOT_MONOTONIC` |
| `py -m unittest discover -s tests` | 1 | 1797 tests，仅能力基线那一条红（§5） |

## 3. 逐条 AC 证据

| AC | 机器证据（exit 0） | 人工步骤（未替签，见收据 §2） |
|---|---|---|
| AC-44 | `test_task_freeze`：删/换 id/改 traces/expected/evidence 五类都报 `E_REVISION_DROPS_ACCEPTED`；拒绝后事件/产物/REGISTRY 逐字不变；只改描述可升版 | 删已受理任务升版 → 报冻结码且无新产物；恢复只改描述 → 通过 |
| AC-50 | `test_drawing_amend` + C-02：rev2、REGISTRY 两条、`reason:repair`、rev1 字节不变、已受理任务 id/traces 不变、重跑幂等 | 已派工图加 repair → amend → 观察 rev n+1 与旧 rev |
| AC-51 | `test_drawing_amend`：越界 traces `E_AMEND_OUT_OF_SCOPE`；动 scope/milestone、加 build 任务 `E_SCOPE_FROZEN`；三种拒绝都无新 revision | 越界 repair → amend；改 scope/milestone → amend |
| AC-52 | `test_scope_change_log` + C-06：加 REQ 通过；缩减写全四段去向通过；缺记录/缺段/虚报/旧任务仍认领/普通升版偷缩分别被拒 | 加 REQ 挂任务 → amend；移出未认领 REQ → 记录；移出已受理引用 → 拒 |
| AC-53 | `test_multi_drawing`：跨图正例通过；未知图/未知任务/自引用 `E_DEPEND_UNKNOWN_DRAWING`；跨图环 `E_DEPENDS_CYCLE`；就绪顺序按依赖 | 注册第二张图 → 跨图依赖 → 改指不存在的图 |
| AC-56 | `test_skip_resume`：superseded 不可复活 + 自动改指；deferred 回 pending 不插队；skipped 依赖 `E_DEPEND_SKIPPED`；缺授权字段拒收 | T02 superseded_by T07 → T03 改指；复活被拒；T04 deferred→resume |

## 4. 关键设计决定（供评审对照）

1. **差集门的比较对象**：任务取自已注册产物（字节 hash 与事件 `json_hash` 对账），
   scope 由上一版 tasks 的 traces 反推（注册图两方向成立），milestone 只认事件
   `payload.milestone`（旧事件退回 hash 对得上的已注册正文）；一律不读 registry 的
   附加字段。读不到就 fail-closed，不拿工作树/索引冒充上一版。
2. **普通升版也写范围记录**：scope 真有增删时 `_commit` 带 `reason:"scope"` +
   `scope_change`，不只 amend 写（REQ-35 的“每次变更留一条范围记录”不区分入口）。
3. **amend 原子性两段语义**：提交前失败三处不变；替换阶段失败事件已在链里，重跑同一条
   amend 幂等重建产物/索引（两条 `os.replace` 故障注入 + 重跑断言）。
4. **重放不写账本**：已注册 hash 的重复校验只复用既有事件，不补写 enrichment；
   旧 revision 的 milestone 恢复路径是“普通 check 升一版”或用 hash 对得上的正文。
5. **skip 改指与调度共用一条链**：`resolve_dependency` 多跳、按失效任务所在图解析
   `superseded_by`，并用 Tarjan SCC 判“改指引入的环”；`ready_tasks` 不把 skipped 任务
   计入就绪或 satisfied。

## 5. 新增码 / 开关（能力基线待督导补）

新增 block 码（`drawing_codes.py` + `docs/DRAWING-CODES.md` §8.18 + 测试）：

- `E_REVISION_DROPS_ACCEPTED`（T01）
- `E_SCOPE_FROZEN`（T04；同时修复了它此前被 `drawing.py` 使用却未登记、会抛 KeyError 的问题）
- `E_AMEND_OUT_OF_SCOPE`（T04）
- `E_DEPEND_UNKNOWN_DRAWING`（T03）
- `E_DEPEND_SKIPPED`（T05）

新增 CLI：`codist.drawing amend` 子命令 + `--reason repair|scope`、`--of`、`--json`、
`--strict/--no-strict`、`--root`。

`drawing.validated` 事件新增三个**可选**键（旧事件/幂等键不变）：`reason`、
`scope_change{added_refs,removed_refs[]}`、`milestone`。

`docs/capability-baseline.json` 按派工硬约束**未改**；`test_code_capability_trace` 的红点
差集恰为：5 个码 + `cli:codist.drawing#amend` + `cli:codist.drawing#opt:--of`。
督导补基线并更新 `FROZEN_BASELINE_DIGEST` 后该条转绿。

## 6. codex 复核

- 第 1 轮（`codex.round1.md`）：P0 0、P1 6、P2 3。
- 第 2 轮（`codex.round2.md`）：6 项已修、P1-5（跨图改指环）与 P2-3（说明）部分修。
- 第 3 轮（`codex.round3.md`）：指定复现已修；新发现 DFS 环标签差集漏检/误报（P1 + P2）。
- 第 4 轮（`codex.round4.md`）：Tarjan SCC 后 **P0=0 / P1=0 / P2=1**（自环在多节点 SCC
  内重复报），并确认“可以交督导验收，本轮限定范围达到 P0=0/P1=0”。
- 第 5 轮（`codex.round5.md`）：**P0=0 / P1=0 / P2=0**，确认自环重复报告已修、
  “新增自环 + 新增非自环”仍报两次，并给出“可交督导验收”。

逐条处置：

| 轮次 | finding | 处置 |
|---|---|---|
| 1 P1-1 | scope amend 绕过冻结 | `amend_findings(scope)` 也调 `accepted_freeze` + 测试 |
| 1 P1-2 | 上一版 scope/milestone 来自未核验 registry | scope 由 traces 反推、milestone 认事件/正文；registry 不再参与 + 3 条测试 |
| 1 P1-3 | 普通 check 改 scope 不落记录 | `revision_delta` 返回记录，`_commit` 带 `reason:"scope"` + 测试 |
| 1 P1-4 | superseded 可降级 deferred 复活 | `fold_skips` 拒绝覆盖 superseded + 测试 |
| 1 P1-5 | 改指后不复查 skip/环 | `resolve_dependency` + 自环/SCC 环判定 + 5 条测试 |
| 1 P1-6 | ready_tasks 列出 skipped | 跳过 skip 表节点、不计入 satisfied + 测试 |
| 1 P2-1 | 空差集虚报 removed_refs | 无条件核对归属 + 测试 |
| 1 P2-2 | skip-resume 正例夹具非法 | 夹具补 deferred 前序，full check 退出 0 |
| 1 P2-3 | 原子性说明与证据不符 | docstring 分两段 + 两个 `os.replace` 故障注入/重跑测试 |
| 3 P1 | DFS 环漏检/误报 | 改 Tarjan SCC，只报“含本图节点且含 moved 边”的分量 + 2 条测试 |
| 4 P2 | 新增自环在已有多节点 SCC 内重复报 | SCC 阶段排除已由逐依赖检查报过的自环 + 1 条测试 |

## 7. 已知差异与交接项

1. **wiring negative 的 `expect_exit` 不一致**：已注册的 `drawings/DRW-0012.md` 里
   W-11/W-12/W-13/W-14 的 negative 写 `expect_exit: 3`，而本轮实测 block 拒绝统一是
   **2**（`is_blocking` → 2，与 `drawing.py` 的全局退出码契约一致）。施工会话不得改
   `drawings/**`；建议督导按注册图纸变更流程修正这四条，或确认保留 3 为“调用错误”
   语义（那样这四条 negative 需要改成调用错误类命令）。本轮按实际行为 2 记录在收据里。
2. **能力基线**：见 §5，`docs/capability-baseline.json` 归督导统一补。
3. **真账本**：施工期间有一次 `check` 对旧事件触发了 enrichment 写账本（2 条），已
   `git checkout -- ledger/current.jsonl` 复原并重建 HEAD 缓存；随后把 enrichment 从
   `_commit` 移除（重放逐字幂等），并核验 `check --stage full drawings/DRW-0012.md`
   前后事件数 163→163、`git status` 对 `ledger/` 与 `drawings/` 干净。
4. **人工 AC 未替签**：AC-44/50/51/52/53/56 的人工步骤与预期观察值写在
   `dispatch/DRW-0012/T06/receipt.md` §2，签字行留空。

## 8. 不在本轮（图纸已声明不做）

REQ-39/AC-55 预算表、REQ-37/AC-54 PRD 升版影响面、REQ-72/AC-91 制品评审机器化：
分别属于 M2 预算图、M1 已注册图与 M4；本图只在边界注记里消费，不假装实现。
