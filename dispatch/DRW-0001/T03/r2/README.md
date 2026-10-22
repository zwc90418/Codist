# T03 实现记录（DRW-0001 rev21）

> 结论：**T03 已实现并通过独立复审判定“能收”**。400 条测试全绿；13 步全过；C-12 事件数 38→38；无 p0/p1。干净检出（无 `ledger/HEAD.json`）全量 400 也 OK。

## 1. 身份与参数

| 项 | 值 |
|---|---|
| 图纸 | `DRW-0001` **rev21**，`drawing_hash = 9b893d82…` |
| PRD | `PRD-0001` **rev8**，`prd_hash = 38f4e15c…` |
| 任务 | `T03`「端到端自检：切段、校验、恢复、派生与三条命令的出口」，13 步 |
| worker | codex `gpt-6.1-sol` / `xhigh`，主路径；r2 授权一行白名单 |
| 评审 | DSH 新会话 `deepseek-flash` / `high`，判“能收” |
| 测试 | 398（T06 后）→ **400**（T03 新增 2 条） |

## 2. 实现内容

- 新增 `tests/test_ledger_e2e.py`（2 条）：临时副本按序跑 `rotate --force`、`verify --full`、`recover`、`plan --check`；断言退出码、事件前缀/数量、`system.recovered` 数量、current 为空、归档字节、PROGRESS 字节；篡改副本 `verify` 2 + 首行 `E_SEGMENT_TAMPERED` 且不写盘。
- `tests/test_plan_segments.py` 的 `DIRECT_ACCESS_ALLOWLIST` 增加一行 `"tests/test_ledger_e2e.py"`（T04 D-03 的“测试名录白名单”，授权登记，不改判定逻辑）。
- `tests/test_cli_exit.py` 的干净检出回归改为 `unlink(missing_ok=True)`，避免无 `ledger/HEAD.json` 的克隆报 `FileNotFoundError`（T06 复审 p2）。

## 3. 13 步（独立复核）

| n | id | 命令 | 期望 | 实际 |
|---|---|---|---|---|
| 1 | C-01 | `codist.ledger rotate --force --root tests/fixtures/replay` | 0 | 0 |
| 2 | C-02 | `codist.ledger verify --full --root tests/fixtures/replay` | 0 | 0 |
| 3 | C-03 | `codist.ledger recover --root tests/fixtures/replay` | 0 | 0 |
| 4 | C-04 | `codist.plan --write` | 0 | 0；`docs/PROGRESS.md` 字节不变 |
| 5 | C-05 | `codist.plan --check` | 0 | 0 |
| 6 | C-06 | `codist.ledger verify --full --root tests/fixtures/tampered` | 2 | 2；首行 `E_SEGMENT_TAMPERED: archive/segment-000001.jsonl seq=2 …` |
| 7 | C-07 | `unittest tests.test_ledger_e2e` | 0 | 0；2 条 |
| 8 | C-08 | `codist.scope_drift check … --task T01` | 0 | 0 |
| 9 | C-09 | `unittest tests.test_dsh_bridge` | 0 | 0；28 条，离线 |
| 10 | C-10 | `unittest tests.test_cli_exit` | 0 | 0；6 条，四条命令全覆盖 |
| 11 | C-11 | `codist.prd check prd/PRD-0001.md` | 0 | 0；15 条 warning（无 error） |
| 12 | C-12 | `codist.drawing check drawings/DRW-0001.md` | 0 | 0；事件数 **38→38** |
| 13 | C-13 | `codist.milestones check docs/MILESTONES.draft.md` | 0 | 0；6 个里程碑覆盖 55 条需求 |

## 4. 机器断言

| id | 结果 |
|---|---|
| X-01 | e2e 四命令 0/0/0/0；篡改副本 2 且带 `E_SEGMENT_TAMPERED` |
| X-02 | 既有事件前缀完整保留、数量不减；健康链 `system.recovered` 不新增 |
| X-03 | 假端点两次 POST + golden cookie；无真实 DSH |
| X-04 | 四条命令半账本 2、首行码、无 Traceback |
| X-05 | 干净账本 `prd check` 0；半账本拒绝由 `test_cli_exit` 断言 |
| X-06 | 同哈希图纸 `drawing check` 0；事件数 38→38 |
| X-07 | 里程碑提案匹配 PRD rev8，6 个里程碑覆盖 55 条需求 |

## 5. 干净检出

- 复制工作树到临时目录（无 `.git`），删除 `ledger/HEAD.json`（该文件被 `.gitignore` 忽略）后：
  - `python -m unittest discover -s tests -t .` → **400 OK**；
  - T03 e2e 2 条 OK；
  - 无 `.lock`/`.tmp` 残留。

## 6. 评审

| 项 | 结论 |
|---|---|
| 总体 | **能收**；无 p0/p1 |
| p2（T06 存量） | 干净检出 `test_cli_exit.py` 无条件删 HEAD → 已修 `missing_ok=True`；干净检出复跑 400 OK |
| p3 | 白名单按文件整文件跳过，T03 未来任何 `current.jsonl` 引用不再被检查；本轮 r2 明确授权文件级 |
| p3 | `.lock` 由命令运行产生、不自动清理；已清理，非账本内容 |

## 7. 记录

- 合同：`dispatch/DRW-0001/T03/r1/prompt.md`、`r2/prompt.md`
- worker：`dispatch/DRW-0001/T03/r2/worker.md`
- 评审：`dispatch/DRW-0001/T03/r2/review.md`
- 本轮未 push、未改图纸/PRD/真实账本。
