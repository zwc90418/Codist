# L1-BUDGET 施工回执

## STATUS

- **结果**：`READY_FOR_ACCEPTANCE`（代码、测试、C-01/C-02/C-03、自评审 Round 4 `PASS (P0=0, P1=0, P2=0)` 全部达成；C-04/C-05 仅存在开工前既有仓库状态引起的 10 条预存失败，详见 EVIDENCE 与 NEXT）
- **写集核对**：严格落在合同允许写集内，**未触碰任何禁改路径**（`worker_prompt.py` 0 diff，`docs/**`、`ledger/**`、`drawings/**`、`prd/**`、`arch/**`、`tests/support.py`、`tests/test_layers.py`、`run/**` 零改动，施工期间零 Git 写操作）
- **行数核对**：
  - `src/codist/ledger_view.py`：**397 / 400 行**（≤ 400）
  - `src/codist/worker.py`：**399 / 400 行**（≤ 400；`if len(l1) > 1024: raise WorkerError(_CONTEXT, ...)` 硬门原样保留）
  - `src/codist/worker_prompt.py`：**153 / 400 行**（未改动）

## CHANGED

| 文件 | 行数 | 改动摘要 |
|---|---|---|
| `src/codist/ledger_view.py` | 397/400 | 引入 `L1_MAX_BYTES = 1024`。当原始 L1 字节数 ≤ 1024 时逐字节保持原样（AC-190 / `tests/test_ledger_view.py` 零回归）；当 > 1024 时按固定确定性顺序逐级压缩：① `forbidden` → `{"count": N, "sha256": content_hash(items)}`（仅在比原列表更短时替换，不膨胀短列表）；② 若仍 > 1024 则从 `current_task` 移除 `goal`（完整目标保留于 Authority `current_task.title`）；③ 若仍 > 1024 则把 `deferred` 压缩为 `{"sha256": content_hash(items), "tasks": ["<drawing_id>/<task_id>", ...]}`（保留每个待恢复原任务身份，满足 REQ-165 / AC-191 c1，且与 L2 完整列表 sha256 绑定）。 |
| `src/codist/worker.py` | 399/400 | ① 在 `_code_context` / `_context` 中把已注册图纸的完整排序去重 `forbidden` 注入 `Authority["forbidden"]`，并严格校验 `L1["forbidden"]` 必须精确匹配完整 `list[str]` 或合法的 `{"count": int, "sha256": content_hash(forbidden)}`（使用 `type(...) is int` 防 Python `1 == True == 1.0` 误放行），失配即抛 `BLOCK_WORKER_CONTEXT`；② 在 `_prepare` 保留 1024 字节硬门与 `build_tier(1)`/`build_tier(2)` 调用，并在 `_context` 之前复核账本尾哈希防并发写撕裂（R6/R18），同时以条目形状校验 + `canonical_bytes` 严格校验 `L1.deferred` 与 `L2.deferred` 一致（防类型隐式相等与 `KeyError`）。 |
| `tests/test_worker_contract.py` | +350 行 | 新增 `L1BudgetContract` 测试类（4 个测试方法）：覆盖大 `forbidden` 压缩 + 删 `HEAD.json` 无缓存逐字节重放 + Authority 完整保留 + 摘要/类型（`float`/`bool`/多余键）篡改拒绝 + 1025 字节硬门仍生效 + 并发账本追加与 T01→T02 切换报 `BLOCK_WORKER_CONTEXT` + 超长 `goal` 与多条 `deferred` 压缩（不膨胀短 `forbidden`、保留全部待恢复任务 ID、拒绝 `revision: True/1.0` 及畸形 L2 条目）+ 真实 `DRW-0027`..`DRW-0030` 全 16 任务（加载图纸钉住的 `prd/PRD-0001.rev40.json` 与 ARCH 快照，解析实际 `L1:`/`Authority:` 段并逐字段用 `canonical_bytes` 比对）。 |

## EVIDENCE

所有证据文件已落盘 `dispatch/M9/L1-BUDGET/run/`。

### C-01：全 16 个 M9 任务 L1 字节数表（`dispatch/M9/L1-BUDGET/run/c01.out`）

命令：`py -X utf8 dispatch/M9/L1-BUDGET/run/c01_probe.py`（退出码 `0`；加载各图钉住的 `prd/PRD-0001.rev40.json` 与 ARCH 快照，解析实际 `prepared.prompt` 的 `L1:` / `Authority:` 段并以 `canonical_bytes` 精确比对全部 8 项身份与禁写字段）

| Task | Rev | L1 Bytes | ≤ 1024 | Compacted | Prompt Bytes |
|---|---:|---:|:---:|:---:|---:|
| DRW-0027/T01 | 1 | 1003 | YES | False | 10750 |
| DRW-0027/T02 | 1 | **658** | YES | **True** | 19912 |
| DRW-0027/T03 | 1 | 1017 | YES | False | 17409 |
| DRW-0028/T01 | 1 | 867 | YES | False | 17478 |
| DRW-0028/T02 | 1 | 871 | YES | False | 14758 |
| DRW-0028/T03 | 1 | 879 | YES | False | 16997 |
| DRW-0028/T04 | 1 | 871 | YES | False | 19672 |
| DRW-0029/T01 | 1 | 933 | YES | False | 18635 |
| DRW-0029/T02 | 1 | 944 | YES | False | 13964 |
| DRW-0029/T03 | 1 | 939 | YES | False | 21679 |
| DRW-0029/T04 | 1 | 921 | YES | False | 15884 |
| DRW-0029/T05 | 1 | 945 | YES | False | 22060 |
| DRW-0030/T01 | 2 | 998 | YES | False | 17318 |
| DRW-0030/T02 | 2 | 1006 | YES | False | 19696 |
| DRW-0030/T03 | 2 | 1003 | YES | False | 18746 |
| DRW-0030/T04 | 2 | 1015 | YES | False | 22997 |

- **最大值**：`1017` 字节（`DRW-0027/T03`），16/16 全部 `≤ 1024`，且 16/16 真实 `worker.prepare(...)` 全部退出 0。

### C-02：真实仓库 `DRW-0027/T02` `worker.prepare`（`dispatch/M9/L1-BUDGET/run/c02.out`）

命令：`py -X utf8 dispatch/M9/L1-BUDGET/run/c02_prepare.py`（退出码 `0`）

- `target=DRW-0027/T02`，`task_kind=align`
- `l1_bytes=658`（修前 1025 字节，压缩后 ≤ 1024）
- `prompt_bytes=19919`
- 实际 `L1:` 片段：
  ```json
  {"active_drawing":{"id":"DRW-0027","rev":1},"blocked_codes":[],"current_task":{"attempt":0,"goal":"对齐既有禁写集、ADR 等价、impact@2 回退与注册归档证据（REQ-171 / AC-197 c1,c3,c4,c5）","id":"T02","state":"current"},"forbidden":{"count":19,"sha256":"e9d25281fa2a861554091dc63288881a2e41078fd981bb00832674a40276485c"},"milestone":"M9","pins":{"arch":{"arch_id":"ARCH-0001","hash":"5c93037d26c2614a4ec73a629a104c32bc14f8a2f1159209b9937cea7d16dbf6","revision":42},"prd":{"hash":"54fae0aff72f32e36cdd1bfa88491ec106980b3c5c6408368ec4cfddf70284cd","id":"PRD-0001","rev":40}},"self_review":{"ambiguous":2,"limit":3,"rounds":null},"stage":null}
  ```
- `Authority.forbidden` 含全部 19 条禁写路径（`matches_drawing=True`），且逐条 grep `prepared.prompt` 全部 `[OK]`：
  `arch/**`、`dispatch/**/dry-run.md`、`docs/MILESTONES.draft.md`、`docs/plan.milestones.json`、`docs/prd-contract-baseline.json`、`drawings/**`、`ledger/**`、`prd/**`、`reqdiscuss/**`、`reviews/**`、`reviews/**/*.placeholder.json`、`src/codist/channel_adapter.py`、`src/codist/drawing.py`、`src/codist/drawing_archive.py`、`src/codist/dry_run.py`、`src/codist/impact_cone_inputs.py`、`src/codist/review_placeholder.py`、`src/codist/slice_digest.py`、`src/codist/worker.py`。
- 身份字段 grep `prepared.prompt` 全部 `[OK]`：`T02`、`"state":"current"`、完整 `title`、`PRD-0001`、`ARCH-0001`、`DRW-0027`、`M9`。

### C-03 / 关联套件 / C-04 / C-05

| id | 命令 / 落盘文件 | 实测结果 |
|---|---|---|
| C-03 | `tests.test_worker_contract tests.test_ledger_query tests.test_layers`（`run/c03.out`） | **exit=0**：`Ran 196 tests in 64.981s — OK (skipped=1)` |
| 关联套件 | `tests.test_ledger_view tests.test_worker_entry tests.test_delegation_anchor tests.test_deferred_resume tests.test_supervisor_wake` | **exit=0**：`Ran 98 tests in 40.471s — OK`（AC-190 c1/c2/c3 零改动全绿） |
| C-04 | `py -X utf8 dispatch/M9/gates.py --milestone M8 --no-suite`（`run/c04.out`） | **12/13 exit=0**（`02-prd`、`03-sources`、`04-claims`、`05-arch`、`06-milestones`、`07-impact`、`07b-impact-cone`、`08-doctor`、`09-closure`、`11-portability`、`11b-ledger`、`12-review-debt` 全绿）；**仅 `10-plan` exit=2**（`E_PROGRESS_STALE: docs\PROGRESS.md 与派生结果不一致`，源于开工前机器督导推进 `ledger/current.jsonl` seq 490–497 但尚未重生成 `docs/PROGRESS.md`，且 `docs/**` 属本任务硬禁改路径）。 |
| C-05 | `py -X utf8 -m unittest discover -s tests -t .`（`run/c05.out` + `run/c05-subprocess-recheck.out`） | `Ran 3772 tests in 1451.654s`（相对基线 3768 净增 4 条新用例，skipped=3）。**0 条本补丁回归**：初跑 30 条失败拆解为 ① 20 条因子进程运行在相对 `PYTHONPATH=src` 下找不到 `codist`，改用绝对 `PYTHONPATH` 复跑 `test_next_preflight`/`test_review_report`/`test_submit_review_report` **34/34 全绿**（`run/c05-subprocess-recheck.out`）；② 8 条为开工前 `docs/PROGRESS.md` 过期（`E_PROGRESS_STALE`，同 C-04 `10-plan`）；③ 2 条为 `test_review_debt`/`test_review_debt_retro` 断言 `EXPECTED_DEBT_TOTAL=52` 而实际 `53`（来自开工前提交 `7ac7b05` 注册的 `ARCH-0001 rev46` 占位行）。 |

## RULING（四条必须达成判据）

1. **全 16 任务 L1 ≤ 1024 且 `worker.prepare` 不抛 `BLOCK_WORKER_CONTEXT`**：**PASS**（C-01 16/16 均 ≤ 1024，最大 1017 字节；`DRW-0027/T02` 由 1025 降至 658 字节；16/16 真实 `worker.prepare` 全通过）。
2. **提示词全文仍含完整禁写集、当前任务 `id`/`state`/目标、PRD/ARCH pin、drawing id+rev、milestone**：**PASS**（C-01 与 `L1BudgetContract.test_m9_all_16_tasks_fit_l1_and_prepare_cleanly` 逐任务解析实际 `L1:` 与 `Authority:` 段并用 `canonical_bytes` 精确比对全部 8 项字段；C-02 逐条 grep 19 条禁写路径全中）。
3. **既有测试不放宽，`test_worker_contract`/`test_ledger_query`/`test_layers` 全绿**：**PASS**（`test_ledger_view.py`、`test_worker_entry.py`、`test_delegation_anchor.py`、`test_layers.py` 均 0 diff；C-03 196 tests OK、关联 98 tests OK、`05-arch` 与 `09-closure --milestone M8` 均 `exit=0`）。
4. **证据含 16 任务字节表 + 真实 `worker.prepare` 长度与关键片段摘录**：**PASS**（见上文 C-01 表与 C-02 摘录，原始收据落盘 `dispatch/M9/L1-BUDGET/run/`）。

## REVIEW

使用 `py -X utf8 scripts/review.py --model gpt-6.2-astra` 完成 4 轮独立只读评审直至清零：
- **Round 1**（`dispatch/M9/L1-BUDGET/review-r1.md`）：`P0=0, P1=2, P2=4` → 全部修复（`deferred` 压缩保留任务 ID 列表、撤销 `worker_prompt.py` 改动回收到 `worker.py`、严格校验 `count` 类型为 `int`、增加 L1/L2 同快照尾哈希与 `deferred` 一致性核验、16 任务测试加载钉住的 PRD 快照）。
- **Round 2**（`dispatch/M9/L1-BUDGET/review-r2.md`）：`P0=0, P1=0, P2=3` → 全部修复（`deferred` 先校验 L2 条目形状再用 `canonical_bytes` 比对、把 `_context` 移至尾哈希复核之后保证并发切换报 `BLOCK_WORKER_CONTEXT`、同步 C-01 探针解析实际 `prepared.prompt`）。
- **Round 3**（`dispatch/M9/L1-BUDGET/review-r3.md`）：`P0=0, P1=0, P2=1` → 全部修复（C-01 探针与 16 任务单测统一用 `canonical_bytes` 精确比对并补 `1 vs True`/`40 vs 40.0` 反例）。
- **Round 4**（`dispatch/M9/L1-BUDGET/review-r4.md`）：**`VERDICT: PASS`（`P0=0, P1=0, P2=0, Note=0`）**。

## NEXT

1. 督导验收本回执并提交 `src/codist/ledger_view.py`、`src/codist/worker.py`、`tests/test_worker_contract.py`。
2. 督导侧补齐两项开工前既有基线漂移：
   - 运行 `py -X utf8 -m codist.plan --write` 重生成 `docs/PROGRESS.md`（消除 C-04 `10-plan` 与 C-05 8 条 `E_PROGRESS_STALE` 失败）；
   - 核对 `tests/test_review_debt.py` / `tests/test_review_debt_retro.py` 的 `EXPECTED_DEBT_TOTAL`（因提交 `7ac7b05` 新增 `ARCH-0001 rev46` 占位行，实际行数已为 53）。
3. 随后恢复机器督导继续派工 `DRW-0027/T02`（实测 `L1 = 658 bytes ≤ 1024`，已不再被 `BLOCK_WORKER_CONTEXT` 阻断）。
