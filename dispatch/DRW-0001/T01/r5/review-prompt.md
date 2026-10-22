# T01 repair 复审（r5）：验 p1 #1 / p1 #2 / p2 #3

你是独立复审者。仓库根。只读，不要修改任何文件、不要 git 写操作、不要 commit、不要安装依赖。

## 背景

第一轮评审（`dispatch/DRW-0001/T01/r4/review.md`）判 T01 **不能收**，2 个 p1：

1. `system.recovered` 未登记进 `ledger_core._CAPABILITIES`，T02 的 validator 写入会被 `E_CAPABILITY` 拒。
2. `HEAD.first_seq` 被写成“段内首 seq”，违反 D-03“`first_seq`/`last_seq`/`last_hash` 是账本全局，rotate 只改 `segment`”。

另有 p2 #3：陈旧 HEAD 指向旧归档段时，`last()` 返回旧段尾、`append` 写重复 seq。

repair 回执：`dispatch/DRW-0001/T01/r5/worker.md`（不要相信，自己跑）。

## 本轮只验这三条是否真的修好

1. **p1 #1**：`allowed_roles("system.recovered") == frozenset({"validator"})`；validator 能 append，worker/system 抛 `CapabilityError` 且 `code=E_CAPABILITY`；测试不是空断言。
2. **p1 #2**：`HEAD.first_seq` 全局为 1：
   - `seed(split=True)` / `tests/fixtures/tampered/ledger/HEAD.json` 的 `first_seq` 已改 1；
   - 连续 rotate 两次（中间 append）后 `first_seq` 仍 1，`last_seq/last_hash` 跟随链尾，`segment` 指向最后一段；
   - 段内首 seq 的旧 HEAD（`first_seq=3`）被 `last()` 重建为 1，且 `verify` 通过。
3. **p2 #3**：archive 1–2 + 3–4、current 空、HEAD 指第一段时，`last()` 返回 seq=4，`append` 得 seq=5，`verify` 通过，不写重复 seq。

## 自跑命令（仓库根，`PYTHONPATH=src`）

- `python -m unittest discover -s tests -t .`（应 0，292 条左右）
- `python -m unittest tests.test_ledger_split tests.test_ledger_codes tests.test_layers tests.test_ledger_read tests.test_watermark tests.test_baseline_gate tests.test_prd_register`
- `python -m codist.ledger verify --full --root tests/fixtures/replay`（0）
- `python -m codist.ledger verify --full --root tests/fixtures/tampered`（2，首行 `E_SEGMENT_TAMPERED` + 段名 + seq）
- `python -m codist.ledger`（3）、`python -m codist.ledger verify --bogus`（3）
- `python -m codist.ledger rotate --force --root tests/fixtures/no-ledger`（2，`E_LEDGER_MISSING`，不建账本）
- 需要时用 `python -c` 探针检查 `HEAD.first_seq`、`allowed_roles`、`last()/append` 序列；临时目录里跑，不要改仓库夹具（`rotate` 会在夹具里生成 `.lock`，这是运行期副作用，已知 p3，提交前会删）。

## 已知不阻断债务（不要重复当阻断）

- **p2 #4**：`Ledger` 类 21 个方法 > `ceilings.type_members=15`，留 T03 收口。
- **p3 #6**：`LedgerBusy` 沿用 `E_SEGMENT_TAMPERED` 码，留后续。
- `tests/fixtures/**/ledger/.lock` 是测试副作用，提交前删除；不作为 T01 阻断。

## 输出

- 结论：**能收** 或 **不能收**（只有 p0/p1 阻断；p2/p3 列出但不阻断）。
- 表格：`位置 / 现象 / 依据（文件行或命令输出）/ 建议 / 级别`。每条指到具体文件行或命令输出；只报真正的问题。
- 最后一行 `REVIEW-END`。
- 中文，结论先行，表格优先。
