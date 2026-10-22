# T01 干跑记录（DRW-0001 rev18）

> 运行：2026-10-22 23:43 – 2026-10-23 00:02（+08:00）
> 结论：**blocked**。C-08 / C-11 被一条旧基线用例挡住；C-09 / C-10 未由 worker 执行，我已独立补跑通过。
> 本文件只记录事实与复核，不改图纸、不合并代码。

## 1. 派工参数

| 项 | 值 |
|---|---|
| 图纸 | `DRW-0001` **rev18**，`drawing_hash = 61b0b084…`；md sha256 `9c454dcb…`；账本 seq 31 |
| PRD | `PRD-0001` **rev6**，`prd_hash = 4e3a6f6e…`；账本 seq 25 |
| 里程碑 | `docs/plan.milestones.json`，账本 seq 26（6 个里程碑 / 53 条需求 / prd_rev 6） |
| 执行器 | `codex exec 0.160.1`；模型 `gpt-6.1-sol`；`model_reasoning_effort=xhigh`；`--sandbox workspace-write` |
| 隔离副本 | `<repo 父目录>/codist-dryrun3/T01`（不含 `.git`、`dispatch/`、`__pycache__`） |
| 基线对照 | `<repo 父目录>/codist-dryrun3/baseline` |
| prompt | `dispatch/DRW-0001/T01/r3/prompt.md`，191 行，sha256 `d3b145ef…` |
| worker 回执 | `dispatch/DRW-0001/T01/r3/worker.md`（原文） |
| worker 用时 | 15:43:16 – 15:58:26 UTC（约 15 分钟）；token 96,007 |

开工前四条核对（全部对上，没有猜）：

| 对象 | 期望 | 实测 |
|---|---|---|
| 图纸 rev18 | `61b0b084dc25…` | md 机器块重算一致；`REGISTRY` 末条一致；ledger seq 31 `payload.drawing_hash` 一致 |
| PRD rev6 | `4e3a6f6e9c64…` | md 机器块重算一致；ledger seq 25 `payload.prd_hash` 一致 |
| 里程碑 | seq 26 = 6 / 53 / prd_rev 6 | 一致 |
| 账本 seq 31 | 链尾，prev_hash = seq 30 | `verify --full` 退出 0；seq 31 prev_hash = seq 30 hash |

## 2. 结论

- **不是实现错**：C-02–C-07 与 C-09/C-10 都独立复跑通过；C-01 的红也能重建。
- **blocked 在一条旧基线用例**：`tests.test_prd_register.RegisterTest.test_missing_ledger_event_is_rebuilt`。它删 `current.jsonl` 但留下 `HEAD.json`，要求 PRD 检查返回 `E_REGISTRY_MISMATCH`、随后重新注册把事件重建出来。rev18 的 D-01 把“缺 current”定为缺段硬拒绝，恢复归 T02；`prd.py` 和该测试文件又都只许改 import，所以 T01 无解。
- **一行夹具修复已验证**：在测试里连 `HEAD.json` 一起删（让账本真正为空），该用例恢复通过，全量 283 条与基线门禁都绿。但这改的是 `import_only` 文件，需要授权（见 §4）。

## 3. 独立复核表（不采信回执，逐条重跑）

| n | id | 命令（`{python}` → `python`） | 期望 | 实际 | 判定 | 证据 / 说明 |
|---|---|---|---:|---:|---|---|
| 1 | C-00 | `python -m unittest discover -s tests -t .` | 0 | 0（基线副本） | 通过 | 245 条 OK；终态副本为 1，原因是同一旧用例（见 C-08），C-00 是开工前步骤 |
| 2 | C-01 | `python -m unittest tests.test_ledger_split` | 1 | 1（红态重建）/ 0（终态） | 通过 | 删掉 `rotate/events/last/verify/verify_chain` 后：13 条中 10 个 `AttributeError`，退出 1；不是导入失败 |
| 3 | C-02 | `python -m codist.ledger rotate --force --root tests/fixtures/replay` | 0 | 0 | 通过 | 终态 current 已空，重复执行为幂等；另在临时副本重建“3 条事件在 current”后首跑：archive 1 段、current 0 字节、HEAD.segment 指向归档；再跑不新增段 |
| 4 | C-03 | `python -m unittest tests.test_ledger_split` | 0 | 0 | 通过 | 13 条 OK |
| 5 | C-04 | `python -m unittest tests.test_watermark` | 0 | 0 | 通过 | 5 条 OK（90% 前置切段、超 100% 完整写入、竞争写者） |
| 6 | C-05 | `python -m codist.ledger verify --full --root tests/fixtures/replay` | 0 | 0 | 通过 | 无输出 |
| 7 | C-06 | `python -m codist.ledger verify --full --root tests/fixtures/tampered` | 2 | 2 | 通过 | stderr 首行：`E_SEGMENT_TAMPERED: archive/segment-000001.jsonl seq=2: …` |
| 8 | C-07 | `python -m unittest tests.test_layers tests.test_ledger_read` | 0 | 0 | 通过 | 5 + 8 = 13 条 OK |
| 9 | C-08 | `python -m unittest discover -s tests -t .` | 0 | **1** | **阻断** | 283 条；1 failure（基线门禁）+ 1 error（旧用例） |
| 10 | C-09 | `python -m codist.ledger` | 3 | 3 | 通过 | `E_USAGE: the following arguments are required: command` |
| 11 | C-10 | `python -m codist.ledger verify --bogus` | 3 | 3 | 通过 | `E_USAGE: unrecognized arguments: --bogus` |
| 12 | C-11 | `python -m unittest tests.test_baseline_gate` | 0 | **1** | **阻断** | 5 条中 1 failure（基线执行）；4 条负例自测通过 |

接线补充：

| 接线 | 命令 | 期望 | 实际 |
|---|---|---:|---:|
| W-02 | `rotate --force --root tests/fixtures/no-ledger` | 2 | 2，`E_LEDGER_MISSING` |
| W-03 | `verify --full`（副本根的真实账本，旧 HEAD 格式） | 0 | 0 |
| W-04 | `verify --full --root tests/fixtures/tampered` | 2 | 2，`E_SEGMENT_TAMPERED` |

基线：

- 独立 discover 得到的 245 条 id 与 `tests/baseline-ids.txt` **逐行相等**（245 / 245）。
- `tests/fixtures/replay`：归档段 3 条 / 1135 字节，current 0 字节，HEAD 5 键且 `segment` 真实存在。
- `tests/fixtures/tampered`：归档 2 条 + current 1 条，归档第 2 条的 `prev_hash` 被改。
- `tests/fixtures/no-ledger/.gitkeep` 存在。

## 4. 阻断详情

**失败用例**：`tests.test_prd_register.RegisterTest.test_missing_ledger_event_is_rebuilt`

```text
tests/test_prd_register.py:182   (root / "ledger" / "current.jsonl").unlink()
tests/test_prd_register.py:186   assertIn("E_REGISTRY_MISMATCH", codes_of(prd.check_file(path, root=root)))
src/codist/prd.py:104            events = Ledger(root).verified_events()
src/codist/ledger_store.py:74    raise _error(CURRENT_NAME, 1, "段缺失")
codist.ledger_core.LedgerError: current.jsonl seq=1: 段缺失
```

语义冲突：

- 旧用例认为“删 current、留 HEAD”只是缓存/登记缺失，重新注册可以把事件补回来。
- rev18 D-01 要求缺段硬失败 `E_SEGMENT_TAMPERED`；D-02/第 9 节把“补建 current”归 T02 的 `recover`；`REQ-47` 要求读取面检查段连续性。
- `tests/test_prd_register.py` 在 `declarations.import_only` 里（只许改 import 行），`src/codist/prd.py` 也只在 import_only 里；T01 不能改该断言，也不能让 `prd.py` 捕获这个错误。
- `tests/baseline-ids.txt` 含该 id，`tests/test_baseline_gate.py` 必须 245 条全过；删/跳过会违反 D-12/D-13。

**已验证的最小修复**（临时副本 `fixcheck`，未改动 T01 副本）：

在测试里删 `current.jsonl` 之后，再删 `HEAD.json`（或直接删整个 `ledger/`）：

```python
(root / "ledger" / "current.jsonl").unlink()
(root / "ledger" / "HEAD.json").unlink()
```

结果：该用例通过；全量 discover 283 条 OK；`tests.test_baseline_gate` 退出 0。

为什么这样改是对的：该用例要测的是“PRD 登记事件缺失后能重建”，不是“缺段恢复”。把账本真正清空后，重建路径仍然被测到；“current 缺失但 HEAD 在”属于结构性拒绝，已由 `tests/test_ledger_read.py::test_missing_current_and_malformed_json_not_swallowed` 覆盖。

**需要授权**：该文件是 `import_only`，所以这不是 worker 能自裁的改动。选项：

1. **派工级 fix-only 授权（推荐，保持 rev18 不动）**：在下一包（r4）里显式授权 T01 改这一行夹具，并写清“这是对旧夹具的修正，不是新能力”；T05 的 `scope_drift` 夹具落地时把这条登记为已声明。
2. **rev19 修复**：在图纸里正式加一条声明/例外（需要改 `drawings/`，与本轮“不改图纸”冲突）。
3. **放宽合同**：把“current 缺失但无归档”当冷启动，保留旧行为；与 D-01/REQ-47/T02 的 recover 归属冲突，不建议。

## 5. 非阻断发现

- `E_SEGMENT_TAMPERED: … seq=2: seq=2: …` 重复了一次 `seq`；D-05 只要求首行含码、段名与 seq，满足，但文案可收一下。
- `tests/fixtures/replay/ledger/.lock` 是运行期锁文件，被留在夹具里；`.gitignore` 只忽略根 `ledger/*.lock`，不忽略嵌套夹具。真正提交前应删除或补 ignore。
- D-06 要求 `test_ledger.py` 的 HEAD 断言迁移“含旧格式用例”；worker 只在该文件改了 import 与 `head_hash → last_hash`，旧格式（`seg/head_hash/snapshot_seq`、缺键、缺 HEAD）用例放在 `tests/test_ledger_split.py` 的 `test_head_legacy_missing_key_and_missing_file_rebuilt`。评审需判定这算不算满足 D-06 的字面要求。
- `test_ledger_read` 的“重名段”用例用了一个 7 位文件名和一个重复 seq 的段；两者都报 `E_SEGMENT_TAMPERED`，但“重名”是间接覆盖。
- 新增/修改行没有绝对路径、盘符；`drawings/`、`prd/`、`ledger/`、`docs/`、`skills/`、`AGENTS.md`、`plan_model.py` 全部未变（manifest 与哈希双重确认）。

## 6. 隔离副本差异（相对 baseline）

- 新增 18、修改 9、删除 0。
- 新增：`ledger_core.py`（240 行）、`ledger_store.py`（335 行）、`ledger_codes.py`（8 行）、`baseline-ids.txt`、6 个测试文件、3 个夹具目录（含 `.gitkeep` 与 replay 的 `.lock`）。
- 修改：`ledger.py`（改为纯 CLI）；7 个 `import_only` 文件只改 import；`test_ledger.py` 改 import + `last_hash` 断言。
- `import_only` 逐文件检查：7/7 只改 import 行。
- 新模块行数均 < 400；`ledger_core` 不 import 文件系统/`ledger_store`；`ledger_store` 不 import `ledger`；`ledger.py` 不被任何模块 import，且无 `Ledger` 类重导出（`test_layers` 5 条全过）。

## 7. 边界

- 代码只在隔离副本里，**没有合并进仓库**；本仓只新增 `dispatch/DRW-0001/T01/r3/`。
- 未改图纸、PRD、真实账本；未 push。
- T02/T04/T05 未开工；T02 的 `recover` 未实现，符合分工。
- 本轮不裁定 §4 的修复；等操作员决定后，下一包再跑 C-08→C-11。

## 8. 复现

```powershell
# 基线（旧代码）
cd <repo 父目录>/codist-dryrun3/baseline
$env:PYTHONPATH = 'src'
{python} -m unittest discover -s tests -t .        # 245 OK

# 终态（worker 产物）
cd <repo 父目录>/codist-dryrun3/T01
$env:PYTHONPATH = 'src'
{python} -m unittest tests.test_prd_register.RegisterTest.test_missing_ledger_event_is_rebuilt   # 1 ERROR
{python} -m unittest discover -s tests -t .        # 283, 1 failure + 1 error
{python} -m unittest tests.test_baseline_gate      # 1 failure

# 最小修复验证（临时副本，不提交）
cd <repo 父目录>/codist-dryrun3/fixcheck
# 在 tests/test_prd_register.py 的 current 删除行后加一行删 HEAD，然后：
{python} -m unittest discover -s tests -t .        # 283 OK
{python} -m unittest tests.test_baseline_gate      # OK
```
