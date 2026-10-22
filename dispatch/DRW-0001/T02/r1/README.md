# T02 实现记录（DRW-0001 rev21）

> 结论：**T02 已实现并通过独立复审判定“能收”**。323 条测试全绿；T01 基线 293 条保持；无 p0/p1，3 条 p2/p3 债务明确记录。
> 本轮直接改主路径，没有另起 dry-run 副本。

## 1. 身份与参数

| 项 | 值 |
|---|---|
| 图纸 | `DRW-0001` **rev21**，`drawing_hash = 9b893d82…` |
| PRD | `PRD-0001` **rev8**，`prd_hash = 38f4e15c…` |
| 任务 | `T02`「冷启动恢复与 system.recovered 的唯一写者」，`ledger_store#recover`，4 步 |
| worker | codex `gpt-6.1-sol` / `xhigh`，主路径 `workspace-write` |
| 评审 | DSH 新会话 `deepseek-flash` / `high`，判“能收” |
| 测试 | 293（T01）→ **323**（T02 新增 30 条） |

## 2. 实现内容

- `src/codist/ledger.py`：新增 `recover` 子命令分支（EP-03 / W-06）；rotate/verify 分支未动。
- `src/codist/ledger_store.py`：新增 `recover(root)` 权威入口（`ledger_store#recover`），保持 400 行；未改 `verify`、`events`、`rotate`、`append` 语义。
- `src/codist/_ledger_recover.py`：恢复私有 helper；先读 archive/HEAD 验完整链，再补建空 current、必要时追加一条 `system.recovered`、重建 HEAD。
- `tests/test_ledger_recover.py`：30 条离线测试，覆盖 D-01、D-02、D-03 断言。

行为要点：
- 健康账本 recover 0、事件数不变；
- 删 HEAD / 旧 HEAD → 重建不写事件；
- HEAD 落后链尾 → 只重建，不拒绝；
- HEAD 同 seq hash 不一致 → 首次 +1 条 `system.recovered`、二次 +0；
- 缺首/中/尾归档段、改中间 payload、seq 空洞/重名 → 2 `E_SEGMENT_TAMPERED`，拒绝路径字节不变；
- 归档齐全、current 缺失 → 0，补建空 current，事件数不变；
- `ledger/` 不存在 → 2 `E_LEDGER_MISSING`，不创建；
- validator 可写，worker/system 被拒 `E_CAPABILITY`。

## 3. 评审

| 项 | 结论 |
|---|---|
| 总体 | **能收**；无 p0/p1 |
| p2 | `HEAD.first_seq/last_seq < 1` 时 `_read_head` 归“非法 HEAD → 重建”，而 D-01 ④ 写“小于链首 → 2”；边界口径需图纸明确（③ vs ④）。不阻断，记 T03/下一版图纸 |
| p3 | `_ledger_recover.py` 不在 `architecture.modules`；按 T05 规则①“新增文件放行”可接受；建议后续登记到 `ledger_store` 的 responsibility |
| p3 | 为压回 400 行删了 `ledger_store.py` 4 处函数间空行，纯格式 diff 混入；后续整理 |

## 4. 独立复核（不采信回执）

| 项 | 结果 |
|---|---|
| C-01 红 | 30 条中 25 条失败，原因 `ledger_store.recover 尚未实现`，exit 1 |
| C-02 | `recover --root tests/fixtures/replay` 0；事件 **3→3**；HEAD/段字节不变 |
| C-03 | `tests.test_ledger_recover` 30 条 OK |
| C-04 | `discover` **323 OK** |
| W-06/W-07 | no-ledger recover 2 `E_LEDGER_MISSING`，未创建 `ledger/` |
| 半账本 | 临时账本 current 缺失、归档完整 → 0，补建空 current，事件 4→4 |
| 幂等 | 坏 hash 首次 4→5、二次 5→5；payload 三键，actor validator |
| 损坏 | 缺首/中/尾段、改 payload → 2，首行 `E_SEGMENT_TAMPERED`，拒绝路径字节不变 |
| 边界 | `verify --full replay` 0；`verify tampered` 2；`ledger`/`verify --bogus` 3/3 |
| 分层 | `ledger_core.py` 无 diff；`verify` 无 diff；`ledger.py` 只加 recover 分支 |
| 规模 | `ledger_store.py` 400 行；`_ledger_recover.py` 102 行 |

## 5. 未解债务

| id | 内容 | 归属 |
|---|---|---|
| T02 p2 | `HEAD.first_seq/last_seq < 1` 的 ③/④ 边界口径未在图纸写死；当前按“非法 HEAD → 重建”实现 | T03/下一版图纸明确 |
| T02 p3 | `_ledger_recover.py` 未进 `architecture.modules`；T05 规则①允许新增文件，后续登记责任 | T05/T06 |
| T02 p3 | `ledger_store.py` 为保持 400 行删了 4 处函数间空行 | T03 整理 |
| T01 p2 #4 | `Ledger` 21 方法 > `type_members=15` | T03 |
| T01 p3 #6 | `LedgerBusy` 沿用 `E_SEGMENT_TAMPERED` 码 | 后续 |

## 6. 记录

- 合同：`dispatch/DRW-0001/T02/r1/prompt.md`
- worker：`dispatch/DRW-0001/T02/r1/worker.md`
- 评审：`dispatch/DRW-0001/T02/r1/review.md`
- 本轮未 push、未改图纸/PRD/真实账本。
