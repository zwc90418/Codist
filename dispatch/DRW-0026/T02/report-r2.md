STATUS: done

# DRW-0026 T02 (r2) 施工交付报告：L4 收口清债台账落盘 `src/codist/ledger_close.py`

## 1. 结论摘要

- **L4 模块落地**：按 ARCH rev44（`arch.registered seq=454`）与 `dispatch/M9/DRAW-M9B/DRW-0026.draft.md`（rev2）新建 `src/codist/ledger_close.py`（`service` 层，**387 行 ≤ 400**），完整实现只读 L4 `stage=close` 推导、七类受管债务 + 未恢复 `deferred` 聚合与确定性规范渲染；不加载/整扫归档正文，不写第二套状态，不反向依赖 `cli` 层。
- **边界保持**：`src/codist/ledger_query.py` 未增 1 行（保持纯 L3，**392 行**）；`src/codist/ledger_view.py` 仅新增 `--tier 4` 薄转发入口 `CloseDebtProjection`（**396 行**）；`src/codist/ledger.py` 显式扩展 `view --tier` 路由（**140 行**），无新增 CLI 开关，能力库存 `486 == ratchet.total (486)`。
- **验收与自评审**：`tests.test_ledger_query`（5/5）、`tests.test_ledger_view`（27/27）、`tests.test_code_capability_trace`（18/18）与 `05-arch` 全部 `exit=0`；独立只读评审最终轮 `dispatch/DRW-0026/T02/review-r2.md` 达成 **`P0=0, P1=0, P2=3, P3=0`**（3 条剩余 P2 与 1 条督导侧合同表述遗留 `P2-14` 均在 §7 显式上报，未自豁免、未越权写 `reviews/**`、未写 Git）。

---

## 2. 逐条 `steps[]` 执行结果

| Step | 阶段 | 命令 | 退出码 | 证据路径 | 实测结果 |
|---|---|---|---:|---|---|
| `C-01` | `red` | `py -X utf8 -m unittest tests.test_ledger_query.LedgerQuery.test_close_projection_no_self_waiver` | `1`（预期红） | `dispatch/DRW-0026/T02/run/r2-01-red.out` | 实现前真实失败：`AssertionError: 3 != 0 : view --tier 4 in stage=close failed: E_FIELD_OUT_OF_RANGE: --tier must be one of {1,2,3}`（非 `ImportError`） |
| `C-02` | `green` | `py -X utf8 -m unittest tests.test_ledger_query.LedgerQuery.test_close_projection_no_self_waiver` | `0` | `dispatch/DRW-0026/T02/run/r2-02-c02.out` | `Ran 1 test in 4.826s — OK` |
| `C-03` | `green` | `py -X utf8 -m unittest tests.test_ledger_query.LedgerQuery.test_tier4_rejected_outside_close_stage` | `0` | `dispatch/DRW-0026/T02/run/r2-03-c03.out` | `Ran 1 test in 16.690s — OK` |

---

## 3. 四个生产文件行数实测（红线 ≤ 400）

| 文件 | ARCH 层级 | 实测行数 | 红线 | 变更说明 |
|---|---|---:|---:|---|
| `src/codist/ledger_close.py` | `service`（`planned`） | **387** | ≤ 400 | 新建；L4 收口阶段推导、七类受管债 + 未恢复 `deferred` 聚合与规范输出（`CloseDebtLedger` / `project_l4` / `build_tier4`） |
| `src/codist/ledger_query.py` | `service` | **392** | ≤ 400 | 未改动（纯 L3 语义，`git diff` 为空） |
| `src/codist/ledger_view.py` | `service` | **396** | ≤ 400 | 仅扩展 `TIERS=(1,2,3,4)`、`build_tier(..., tier=4)` 转发与薄入口 `CloseDebtProjection`（+14/-2 行） |
| `src/codist/ledger.py` | `cli` | **140** | ≤ 400 | 显式更新 `view --tier` 的 `metavar`/`help` 路由，保留 `{1,2,3}` 帮助兼容（+2/-2 行） |

### 能力库存实测

- `enumerate_inventory(Path("."))` = **486**，`docs/capability-baseline.json` `ratchet.total` = **486**（`match=True`）。
- `py -X utf8 -m unittest tests.test_code_capability_trace`：`Ran 18 tests — OK`（`exit=0`）。
- 本轮未新增 CLI 开关，故 `docs/capability-baseline.json` 无需改动。

---

## 4. 验收测试与 13 门禁结果

全部验收命令已通过 `Tee-Object -Append` 追加至 `dispatch/DRW-0026/T02/run/gates.log`（未人工改写日志）：

- `py -X utf8 -m unittest tests.test_ledger_query`：`Ran 5 tests in 23.830s — OK`（`exit=0`）
- `py -X utf8 -m unittest tests.test_ledger_view`：`Ran 27 tests in 12.911s — OK`（`exit=0`）
- `py -X utf8 dispatch/M9/gates.py --milestone M8 --no-suite`：13 项中 **10 项 `exit=0`**，**3 项 `exit=2`**（均为工作区督导侧前置未注册/待转正状态，均在禁写目录，非本轮代码引入）：

| 门禁 | 退出码 | 说明 |
|---|---:|---|
| `02-prd` | `0` | 通过 |
| `03-sources` | `0` | 通过 |
| `04-claims` | `0` | 通过 |
| `05-arch` | `0` | 通过（仅施工期预期告警 `W_ARCH_PLANNED_MATERIALIZED` + `W_ARCH_BUDGET_UNCALIBRATED`） |
| `06-milestones` | `0` | 通过 |
| `07-impact` | `2` | **督导侧前置状态**：工作区 `drawings/DRW-0026.md` 已被督导预写为 rev2 草稿但尚未注册（等待本轮 `c2` 用例落盘后再由督导注册） |
| `07b-impact-cone` | `0` | 通过 |
| `08-doctor` | `0` | 通过 |
| `09-closure` | `2` | **督导侧前置状态**：`closure.py` 要求 `allow_planned_on_disk=False`，需督导在验收后将 `ARCH-0001` 中 `ledger_close` 由 `planned` 转正为 `existing` |
| `10-plan` | `2` | **督导侧前置状态**：`docs/PROGRESS.md` 相对未注册 rev2 草稿过旧，需督导在注册后重刷 |
| `11-portability` | `0` | 通过 |
| `11b-ledger` | `0` | 通过 |
| `12-review-debt` | `0` | 通过 |

---

## 5. 自评审记录与计数（模型：`gpt-6.2-astra`，只读）

所有评审报告均由 `scripts/review.py` 实际落盘，轮次与计数与文件末尾逐字一致，且本交付报告在最终评审落盘后才编写（期间零代码改动）：

| 轮次 | 落盘文件 | 计数（逐字摘录） | 处置状态 |
|---|---|---|---|
| 初评（Round 1） | `dispatch/DRW-0026/T02/review-r2-round1.md` | `P0=0, P1=6, P2=8, P3=0` | 全部修复并复审 |
| 复审 #1（Round 2） | `dispatch/DRW-0026/T02/review-r2-round2.md` | `P0=0, P1=6, P2=6, P3=0` | 代码/测试项全部修复并复审；`P2-14` 单列为督导遗留 |
| 复审 #2（Round 3） | `dispatch/DRW-0026/T02/review-r2-round3.md` | `P0=0, P1=3, P2=5, P3=0` | 全部 3 P1 与 5 P2 修复并复审 |
| 复审 #3（最终） | `dispatch/DRW-0026/T02/review-r2.md` | **`P0=0, P1=0, P2=3, P3=0`** | **P0/P1 清零**；达 3 轮复审上限，3 条剩余 P2 + `P2-14` 按规上报督导 |

---

## 6. `git status --porcelain` 与写集边界核验

- **本轮写集内变更（未执行任何 Git 写操作）**：
  - `?? src/codist/ledger_close.py`（新建）
  - ` M src/codist/ledger_view.py`
  - ` M src/codist/ledger.py`
  - ` M tests/test_ledger_query.py`
  - `?? dispatch/DRW-0026/T02/review-task-r2.md`
  - `?? dispatch/DRW-0026/T02/review-r2-round1.md`
  - `?? dispatch/DRW-0026/T02/review-r2-round2.md`
  - `?? dispatch/DRW-0026/T02/review-r2-round3.md`
  - `?? dispatch/DRW-0026/T02/review-r2.md`
  - `?? dispatch/DRW-0026/T02/run/r2-01-red.out`
  - `?? dispatch/DRW-0026/T02/run/r2-02-c02.out`
  - `?? dispatch/DRW-0026/T02/run/r2-03-c03.out`
  - `dispatch/DRW-0026/T02/run/gates.log`（仅工具追加）
  - `dispatch/DRW-0026/T02/report-r2.md`（本文件）
- **写集内未改动**：`src/codist/ledger_query.py`、`docs/capability-baseline.json`。
- **共享工作区中既有非本轮文件（全部未触碰）**：`M dispatch/DRW-0026/dry-run.md`、`M dispatch/M8/OPS-LOG.md`、`M dispatch/M9/DRAW-M9B/DRW-0026.draft.md`、`M dispatch/M9/SUPERVISOR-STATE.md`、`M drawings/DRW-0026.md`、`M scripts/dispatch_session.py`、`M src/codist/drawing_relations.py`、`M tests/change_support.py`、`?? reviews/DRW-0026.rev2.placeholder.json`、`?? tests/test_dry_run_timestamp_gate.py` 及 `dispatch/C10-*` / `dispatch/DRW-0019` / `dispatch/DRW-0023` / `dispatch/DRW-0027` / `dispatch/DRW-0028` / `dispatch/M8` / `dispatch/M9` 历史目录。
- **禁写区确认**：未改动 `prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`reqdiscuss/**`、`docs/**`。

---

## 7. 遗留项（供督导裁决，worker 严禁自豁免或越权挂账）

### 7.1 最终评审 `review-r2.md` 剩余 3 条 P2（提请督导决定挂 `reviews/P2-DEBT.json` 还是随 T03/补丁清零）

1. **`P2`（`src/codist/ledger_close.py:253`，`AC-195/c2`、`R17`、`R22`）**：同版工作稿仅修改围栏外 Markdown 正文（机器块哈希不变）但归档 `drawings/archive/<id>.rev<rev>.md` 字节仍匹配 `@2` 报告时，`_verified_drawing` 先命中工作稿导致字节摘要比对失败、未再回退归档校验。建议后续让 `@2` 字节复核同时尝试匹配工作稿与归档候选，并补围栏外正文漂移正例。
2. **`P2`（`src/codist/ledger_close.py:337`，`AC-195/c2`、`R5`）**：rev2/T02 `deferred(resume_after=T01)` 且 rev2/T01 已验收后，若事件流中再出现迟到的同图 rev1/T02 带依赖 `deferred`，`deferred_resume.resume_hints` 按 `(owner, task_id)` 覆盖 rev2 候选，导致 L4 四元组匹配拿不到 rev2 提示而输出 `ready_to_resume=False`。建议过滤或按版本隔离 `resume_hints` 输入并补回归用例。
3. **`P2`（`tests/test_ledger_query.py:1700`，`DRW-0026/W-03`、`R6`、`R15`）**：`queue.json` 异常反例用的是目录而非断链符号链接；目录本身在 `SupervisorQueue.read()` 也会走 `OSError`，未能独立隔离 `_check_file_kind` 对断链触发 `FileNotFoundError` 的保护。建议在支持 symlink（或通过可控夹具/mock `lexists`/`is_file`）的用例中显式验证断链场景。

### 7.2 督导侧合同与收尾遗留

1. **督导遗留 `P2-14`（`dispatch/M9/DRAW-M9B/DRW-0026.draft.md:343` `W-05` 口径冲突）**：草稿 `W-05` 将「非 close 阶段」与「受管债表损坏」并列写成 `E_FIELD_OUT_OF_RANGE`（退出 3）且「不读任何受管债表」。不读文件无法判损坏，本轮按实际可实现语义分离为：非 close 阶段退出 `3`（`E_FIELD_OUT_OF_RANGE`、零债表 I/O），close 阶段债表损坏退出 `2`（各表专属错误码、stdout 为空）。请督导在 `DRW-0026` rev2 注册前确认并拆分 `W-05` 文案。
2. **督导侧注册与转正后置动作**：本轮 `c2` 测试方法已落盘，请督导按序执行：① 注册 `DRW-0026` rev2；② 将 `ARCH-0001` 中 `ledger_close` 由 `planned` 转正为 `existing`；③ 重刷 `docs/PROGRESS.md`。完成后 `07-impact`、`09-closure`、`10-plan` 三门即可转绿。
