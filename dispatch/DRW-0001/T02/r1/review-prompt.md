# 独立评审：DRW-0001 rev21 / T02

你是独立评审者。仓库根。只读审查，**不要修改任何文件、不要 git 写操作、不要 commit、不要安装依赖**。

## 输入

- 图纸 `drawings/DRW-0001.md` rev21 的 T02 段 / `drawings/DRW-0001.rev21.json`
- 派工合同：`dispatch/DRW-0001/T02/r1/prompt.md`
- worker 回执：`dispatch/DRW-0001/T02/r1/worker.md`（不要相信，自己跑）
- 当前改动：`git status`、`git diff`、`src/codist/_ledger_recover.py`、`tests/test_ledger_recover.py`
- T01 已 accepted；`system.recovered` 能力行由 T01 的 `ledger_core` 交付，T02 只消费

## 合同（T02）

- D-01 `codist.ledger recover`：① ledger/ 不存在 → 2 `E_LEDGER_MISSING`；② 读取面 seq 空洞/段重名/链哈希不通过 → 2 `E_SEGMENT_TAMPERED`；③ HEAD 读不出（缺失/旧键/非法）→ 重建不写；④ HEAD 首/尾 seq 落在链范围外 → 2；范围内只走⑤⑥，不许拒；⑤ 范围对得上且该 seq hash 一致 → 只重建不写；⑥ 同 seq hash 不一致 → 写一条 `system.recovered` 再重建，幂等；重建后补建缺失的 `current.jsonl`（不写事件）。
- D-02 `system.recovered` 只允许 validator；actor `{"role":"validator","id":"codist.ledger"}`；payload 固定 `{head_seq, head_last_hash, chain_len}`；幂等键 `(type,last_hash)`；worker/system 被拒 `E_CAPABILITY`。
- D-03 `verify --full` 只加断言，不改实现。
- 入口 `EP-03`、接线 `W-06/W-07/W-10`。

## 自跑命令（仓库根，`PYTHONPATH=src`）

- `python -m unittest discover -s tests -t .`（应 0，323 条左右）
- `python -m unittest tests.test_ledger_recover`（0）
- `python -m codist.ledger recover --root tests/fixtures/replay`（0，事件数不变）
- `python -m codist.ledger recover --root tests/fixtures/no-ledger`（2，`E_LEDGER_MISSING`，不建账本）
- `python -m codist.ledger verify --full --root tests/fixtures/replay`（0）
- `python -m codist.ledger verify --full --root tests/fixtures/tampered`（2，首行 `E_SEGMENT_TAMPERED`）
- `python -m codist.ledger`（3）、`python -m codist.ledger verify --bogus`（3）
- 用临时目录构造：删 HEAD → 0 且事件数不变；HEAD.last_seq 落后链尾 → 0 只重建；HEAD.last_hash 与同 seq 不一致 → 首次 +1 `system.recovered`、二次 +0；缺首/中/尾归档段 → 2；改中间段 payload → 2；归档齐全但 current 缺失 → 0 且补建空 current；缺 current + 坏 HEAD hash → 首次 +1、二次 +0。

## 重点判断

1. **recover 不是第二个读取面**：消费者不经过它；它只修 HEAD/补建空 current，不能改/重排/重写归档段；`verify` 不能写事件。
2. **半账本**：current 缺失但归档齐全时，recover 应直接看 archive/HEAD，不能因为读面拒绝就失败；补建空 current 后事件数不变。
3. **幂等**：同一 `head_last_hash` 第二次 recover 不再追加；payload 恰好三键；actor 恰好 validator。
4. **范围**：HEAD 首/尾 seq 小于链首或大于链尾才是 2；“HEAD 落后”不是损坏，必须只重建。
5. **新文件 `src/codist/_ledger_recover.py`**：它不在图纸 `architecture.modules` 列表里。判断这是否违反模块契约（p1/p2），还是按 T05 的“新增文件放行”可接受；给出明确级别。
6. **代码质量**：`ledger.py` 是否只加了 recover 分支；`ledger_store.py` 是否仍是 400 行；`ledger_core` 能力行/`verify` 是否未被 T02 修改；测试是否空断言/只断退出码。
7. **T01 已知债务** p2 #4（Ledger 21 方法 > 15）、p3 #6（LedgerBusy 码）不重复当阻断。

## 输出

- 结论：**能收** 或 **不能收**（只有 p0/p1 阻断）。
- 表格：`位置 / 现象 / 依据（文件行或命令输出）/ 建议 / 级别`。每条指到具体文件行或命令输出；只报真正的问题。
- 最后一行 `REVIEW-END`。中文，结论先行，表格优先。
