# T02 派工提示（DRW-0001 rev21，主路径实现）

你是本任务的 worker。**直接在仓库根实现**，不要复制到隔离目录，不要另起 dry-run 副本。只做 T02，不要顺手做 T03/T04/T05/T06/T07。

## 0. 开工前

1. `python -V` 必须是 3.12.x；`PYTHONPATH=src`；所有命令在仓库根执行。
2. 基线：`python -m unittest discover -s tests -t .` 应为 **293 条通过**、退出 0（T01 已 accepted）。
3. 读 `docs/HANDOFF-REV21.md`、`drawings/DRW-0001.md` 的 T02 段与 `drawings/DRW-0001.rev21.json` 对照；合同以本提示为准，冲突按第 11 节 `propose(repair)`。
4. 不跑 `git`、不 commit、不联网、不安装依赖。

## 1. 任务身份

- 图纸：`DRW-0001` **rev21**，`drawing_hash = 9b893d82…`
- PRD：`PRD-0001` **rev8**，`prd_hash = 38f4e15c…`
- 任务：`T02`「冷启动恢复与 system.recovered 的唯一写者」，`kind = build`，前置 `prd_registered(PRD-0001,8)` 且 T01 accepted
- traces：REQ-01 / REQ-04 / REQ-48；AC-06 / AC-07 / AC-64
- 入口：`EP-03` `python -m codist.ledger recover [--root PATH]`，超时 60s
- 接线：`W-06`（EP-03 → `ledger#main`，no-ledger 退 2 `E_LEDGER_MISSING`）、`W-07`（`ledger#main → ledger_store#recover`，HEAD 与链不符时写一条 `system.recovered` 后仍 0；账本缺失才 2）、`W-10`（`ledger_store#recover → ledger_core#allowed_roles`，role=worker/system 写 `system.recovered` 必须被拒 `E_CAPABILITY`，由 `test_ledger_recover` 断言）

## 2. 权限与边界

- `authority_of`：`ledger_store#recover`。
- `ledger.py` 只允许为 `recover` 增加一个子命令分支与调用；**不改** rotate/verify 的分支、退出码与输出；理由：T02 的 authority `ledger_store#recover` 经 W-06/W-07 与 `ledger#main` 直接相连，`ledger.py` 是边的另一端。
- `ledger_core.py` 的 `allowed_roles` 与 `system.recovered` 能力行由 T01 交付，**T02 只消费，不修改**。
- `ledger_store#verify` 的实现归 T01；**T02 只加断言，不改 verify**。
- 不修改 T01 的 `events/last/rotate/append` 语义；可以新增仅供 `recover` 使用的私有 helper。
- 不改 `plan_model.py`、`plan.py`、`scope_drift.py`、`dsh_bridge.py`；不改图纸/PRD/docs/真实账本。
- 不写 `system.recovered` 以外的任何新事件；不得让 `verify` 写事件；不得重排/重写归档段。
- 不跑 `git`；不用 `|| true` / `; echo` 伪造退出码。

## 3. 交付物（rev21 原样）

| id | 路径 / 名称 | 要求 |
|---|---|---|
| `D-01` | `codist.ledger recover` | 命中即止：① `ledger/` 不存在 → 2（`E_LEDGER_MISSING`）；② 读取面报 seq 空洞/段重名或哈希链不通过 → 2（`E_SEGMENT_TAMPERED`）；③ HEAD 读不出（缺失/旧键/非法）→ 重建不写；④ HEAD 的首/尾 seq 落在链的**范围外**（小于链首=头丢段，大于链尾=尾丢段）→ 2；**落在范围内**只走⑤⑥，不许拒；⑤ 范围对得上且该 seq hash 一致 → 只重建不写；⑥ 同 seq hash 不一致 → 写一条 `system.recovered` 再重建，幂等。重建后补建缺失的 `current.jsonl`（不写事件） |
| `D-02` | `system.recovered` 的能力登记（消费 T01） | 能力表里 `system.recovered` 只允许 validator，那一行由 T01 的 `ledger_core` 交付；`recover` 用 actor `{"role":"validator","id":"codist.ledger"}` 写入，payload 固定 `{head_seq, head_last_hash, chain_len}`，幂等键 `(type, last_hash)`；role=worker 与 role=system 写入被拒并报 `E_CAPABILITY` |
| `D-03` | `codist.ledger verify --full`（加固，只加断言） | `verify --full` 的拒绝收据（实现归 T01 的 `ledger_store#verify`）：归档段被改写点名段与 seq；缺段报 `E_SEGMENT_TAMPERED` 并点名期望与实际；本任务只加断言，不改 `verify` 的实现 |

## 4. 步骤（严格按顺序，逐条真跑，记录真实退出码）

| n | id | 动作 | 命令 | 期望退出 |
|---|---|---|---|---|
| 1 | `C-01` | 写冷启动两条分支、幂等与能力登记的测试（先红） | `python -m unittest tests.test_ledger_recover` | 1 |
| 2 | `C-02` | 实现 `recover`；能力表与 `verify` 的行为归 T01，这一步只验证已被消费 | `python -m codist.ledger recover --root tests/fixtures/replay` | 0 |
| 3 | `C-03` | 复跑第 1 步那份测试，必须转绿 | `python -m unittest tests.test_ledger_recover` | 0 |
| 4 | `C-04` | 全量回归 | `python -m unittest discover -s tests -t .` | 0 |

补充：
- `C-01` 的红必须来自“`recover` 尚未实现”，不能是测试文件语法错；回执贴失败原因。
- `C-02` 在健康 `tests/fixtures/replay` 上必须退出 0 且**不追加任何事件**（事件数不变）；不得在健康账本上写 `system.recovered`。
- 写 `system.recovered` 的场景用临时目录构造，不要污染 `tests/fixtures/replay`。

## 5. 机器断言

| id | 断言 | 由哪步证明 |
|---|---|---|
| `X-01` | 删 HEAD 后重建且事件数不变；改坏 last_hash 后首次 +1 条 `system.recovered`、二次 +0；删链尾归档段、删链首归档段、改中间段一条 payload 三种都在 2 上被拒并报 `E_SEGMENT_TAMPERED`；归档齐全但 `current.jsonl` 缺失（崩在改名与新建之间）时补建空 current 并退出 0；HEAD.last_seq 落后链尾（事件已落盘、HEAD 没更新，最普通的崩溃）时只重建 HEAD、不拒绝 | `C-03` |
| `X-02` | role=validator 写入成功且同一 last_hash 只一条；role=worker 与 role=system 写入被拒并报 `E_CAPABILITY` | `C-03` |
| `X-03` | 全量测试 0 失败 | `C-04` |

## 6. 关键语义（照做，别自己发挥）

1. **recover 是修复面，不是第二个读取面**：它可以直接看 `ledger/`、`archive/`、`HEAD.json`；消费者仍然只许走 T01 的 `events()`。`recover` 只修 HEAD/补建空 current，**不改归档段内容、不重排段**。
2. **结构损坏 vs 缓存缺失**：缺段/段重名/seq 空洞/链哈希不通过是篡改 → 2 `E_SEGMENT_TAMPERED`，不修不写；HEAD 缺失/旧键/非法是缓存缺失 → 重建不写。
3. **HEAD 范围**：`first_seq`/`last_seq` 是账本全局（正常为 1 和链尾）。`last_seq` 小于链首或大于链尾、`first_seq` 小于链首或大于链尾 → 2。落在范围内时，不因“HEAD 落后”而拒绝；`last_seq` 落在范围内且 `last_hash` 一致 → 只重建；不一致 → 写 `system.recovered` 再重建。
4. **半账本**：`ledger/` 在、`HEAD.json` 在、`current.jsonl` 缺失，且归档链完整 → 退出 0，补建空 `current.jsonl`，不改归档、不写事件（除非同时命中 hash 不一致）。
5. **幂等**：同一不一致状态第二次 `recover` 不再写 `system.recovered`；payload 固定 `{head_seq, head_last_hash, chain_len}`，`head_seq`/`head_last_hash` 取修前 HEAD，`chain_len` 取链长；用已有事件或重建后的 HEAD 去重，测试必须验证第二次 +0。
6. **能力**：`system.recovered` 只允许 validator；worker/system 写入抛 `CapabilityError` 且 `code=E_CAPABILITY`。不要修改 `ledger_core._CAPABILITIES`。

## 7. 测试要求

- 新增 `tests/test_ledger_recover.py`，至少覆盖：
  - 健康账本：`recover` 0、事件数不变、HEAD 字节不变（或规范重建但内容一致）、不写事件；
  - 删 HEAD：0、事件数不变、HEAD 重建；
  - HEAD.last_seq 落后链尾：0、只重建、不写事件；
  - HEAD.last_hash 与同 seq 不一致：首次 +1 `system.recovered`，第二次 +0；
  - 删链尾归档段 / 删链首归档段 / 改中间段 payload：均 2 `E_SEGMENT_TAMPERED`，不写事件；
  - 归档齐全、current 缺失：0、补建空 current、事件数不变；
  - `ledger/` 不存在：2 `E_LEDGER_MISSING`，不创建；
  - role=validator 写入成功；worker/system 被拒 `E_CAPABILITY`（可直接用 `Ledger.append` 断言，W-10）。
- 测试用 tempdir 构造；不要依赖 `tests/fixtures/replay` 的可变状态。需要固定事件时用 `tests.test_ledger_split.fixed_events` / `write_events`（只读引用）。
- 断言首行码，不只退出码；`C-02` 必须断言 replay 事件数不变。

## 8. 收尾

1. 删除测试产生的 `tests/fixtures/**/ledger/.lock` 与临时文件。
2. 跑并记录：
   - `python -m unittest discover -s tests -t .`（0，条数记录）
   - `python -m unittest tests.test_ledger_recover`（0）
   - `python -m codist.ledger recover --root tests/fixtures/replay`（0，事件数不变）
   - `python -m codist.ledger recover --root tests/fixtures/no-ledger`（2，`E_LEDGER_MISSING`，不建账本）
   - `python -m codist.ledger verify --full --root tests/fixtures/replay`（0）
   - `python -m codist.ledger verify --full --root tests/fixtures/tampered`（2，首行 `E_SEGMENT_TAMPERED`）
   - `python -m codist.ledger`（3）、`python -m codist.ledger verify --bogus`（3）
3. 回执写到执行器 `-o` 指定文件：结论、步骤表、交付物、X-01..X-03、改动清单、测试条数、未解风险；最后一行 `T02 回执结束。`

## 9. 出现下列情况即任务未完成

- `C-01` 退出 1 但原因是测试本身写错。
- `C-02` 在健康账本上追加了事件。
- 同一不一致状态被 `recover` 两次写成两条 `system.recovered`。
- `recover` 修改/重排/重写归档段，或让 `verify` 写事件。
- 把结构损坏当缓存缺失静默修复。
