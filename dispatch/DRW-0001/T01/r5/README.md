# T01 实现记录（DRW-0001 rev21）

> 结论：**T01 已按 rev21 实现并通过独立复审判定“能收”**。293 条测试全绿；基线 245 条保持；2 个 p1 已修，1 个 p2 加固，剩余 2 条债务明确留给后续。
> 本轮直接改主路径，没有另起 dry-run 副本。

## 1. 身份与参数

| 项 | 值 |
|---|---|
| 图纸 | `DRW-0001` **rev21**，`drawing_hash = 9b893d82…`，账本 seq 38 |
| PRD | `PRD-0001` **rev8**，`prd_hash = 38f4e15c…`，账本 seq 35 |
| 任务 | `T01`「跨段读取面、切段与 HEAD」，14 项交付 / 13 步 |
| worker | codex `gpt-6.1-sol` / `xhigh`，主路径 `workspace-write`；r4 实现、r5 repair |
| 评审 | DSH 新会话，`deepseek-flash` / `high`；r4 判“不能收”（2 p1），r5 判“能收” |
| 测试 | 245（基线）→ 286（r4）→ 292（r5）→ **293**（独立复核补 1 条边界回归） |

模型说明：账号里 `deepseek-v4.1-flash(1017)` 与 `deepseek-v4-flash` 均被 `session/selectModel` 判为 `model-unavailable`；实际可用的是 `deepseek-flash`（high）。两轮评审都用它。评审会话：`session-ab28d4dd…`（r4）、`session-a1056676…`（r5）。

## 2. 实现内容

- 新增 `src/codist/ledger_core.py`：封套、`EVENT_TYPES` 31 类、`allowed_roles`（含 `system.recovered → validator`）、`verify_chain`、`should_rotate`。
- 新增 `src/codist/ledger_store.py`（400 行）：跨段读取、`last`、`append` 水位切段、HEAD 5 键缓存、`rotate`、`verify`、单写者锁。
- 新增 `src/codist/ledger_codes.py`：4 个拒绝码 + fix；`E_USAGE` 留在 CLI。
- `src/codist/ledger.py`：只做 argparse/退出码/`{code}: {detail}`；无重导出、不被任何模块 import。
- `src/codist/prd.py`：只加 `except LedgerError` 出口（D-14），不动校验逻辑。
- 3 个 `import_only` src 文件 + `test_drawing_contract.py` 只改 import；`test_ledger.py` 迁 `head_hash → last_hash`；`test_prd_register.py` 空账本夹具改删整个 `ledger/`，新增半账本退出 2 断言。
- 新增 6 个测试文件 / 夹具：`test_ledger_split`、`test_watermark`、`test_layers`、`test_ledger_read`、`test_ledger_codes`、`test_baseline_gate`；`tests/baseline-ids.txt` 245 条；三类夹具。
- `.gitignore` 增加 `**/ledger/*.lock`，避免夹具运行期锁文件入库。

## 3. 评审与修复

| 轮 | 结论 | 关键项 |
|---|---|---|
| r4 评审 | **不能收**（2 p1 / 2 p2 / 2 p3） | p1 #1 `system.recovered` 未登记；p1 #2 `HEAD.first_seq` 是段内首 seq，不是全局；p2 #3 陈旧 HEAD 返回旧段尾；p2 #4 `Ledger` 21 方法 > 15；p3 #5 夹具 `.lock`；p3 #6 `LedgerBusy` 码 |
| r5 repair | completed | 加 `system.recovered → validator` + 3 条权限测试；`first_seq` 改全局、连续 rotate 两次不变、旧 HEAD 重建；`_cached_last` 核对链尾段 + 陈旧 HEAD 回归 |
| r5 复审 | **能收** | 3 条修复实测通过；p2 #4 / p3 #6 维持债务，不阻断 |
| 独立复核补修 | 293 OK | 空 current + 陈旧 HEAD 时 `append` 会沿用旧 `first_seq`（D-03 边界）；改为恒写全局 1，补 `test_append_to_empty_current_with_stale_head_uses_global_first_seq` |

## 4. 独立复核（不采信回执）

| 项 | 结果 |
|---|---|
| 图纸/PRD hash | `9b893d82…` / `38f4e15c…`，与账本 seq 38 / seq 35 一致 |
| C-00 基线 | HEAD 快照 `git archive HEAD` 跑 **245 OK** |
| C-01 红 | 临时副本删 3 个新模块后跑：14 个 `AssertionError`，exit 1，失败原因“尚未实现”，不是导入失败 |
| C-02 | 终态 current 空、archive 1 段 3 条、HEAD 指归档、`last_seq/last_hash` 不变；空段再 rotate 0 且不新增段 |
| C-03/C-04 | 18 / 4 条 OK；水线覆盖字节与条数两种 90%，超 100% 完整写入 |
| C-05 | `verify --full replay` 0 |
| C-06 | `verify --full tampered` 2，首行 `E_SEGMENT_TAMPERED: archive/segment-000001.jsonl seq=2 …` |
| C-07 | `test_layers` + `test_ledger_read` 14 条 OK |
| C-08 | `discover` **293 OK** |
| C-09/C-10 | 3 / 3，`E_USAGE` |
| C-11 | 基线门禁 5 条 OK，实跑 245 条 |
| C-12 | 半账本 `prd check` 退出 2，首行 `E_SEGMENT_TAMPERED`；空账本 `E_REGISTRY_MISMATCH` → 重建 → 0 |
| 接线 | `rotate no-ledger` 2 `E_LEDGER_MISSING`（不建账本）；`verify --full` 真实根账本 0；`verify tampered` 2 |
| 边界 | `ledger.py` 无重导出；`ledger_core` 不 import io；`ledger_store` 不 import cli；import_only 4/4 只改 import；`plan_model.py`/`plan.py`/`scope_drift.py`/`dsh_bridge.py` 未动；无绝对路径/主机名/凭据 |
| 规模 | `ledger_store.py` 400 行（未超 400）；`Ledger` 21 方法（超 15，债务） |

## 5. 未解债务

| id | 内容 | 归属 / 到期 |
|---|---|---|
| p2 #4 | `Ledger` 类 21 个方法 > `ceilings.type_members = 15` | T03 收口前拆 `_Segments` / `_HeadCache`，或按 R1 登记 owner+到期日 |
| p3 #6 | `LedgerBusy` 沿用 `E_SEGMENT_TAMPERED`，CLI 未单独区分并发冲突 | 后续给 busy 可区分出口（需图纸补码）；当前不阻断 |

## 6. 记录

- worker：`dispatch/DRW-0001/T01/r4/worker.md`、`dispatch/DRW-0001/T01/r5/worker.md`
- 评审：`dispatch/DRW-0001/T01/r4/review.md`、`dispatch/DRW-0001/T01/r5/review.md`
- 合同：`dispatch/DRW-0001/T01/r4/prompt.md`、`r5/prompt.md`
- 本轮只改主路径；未 push、未改图纸/PRD/真实账本。
