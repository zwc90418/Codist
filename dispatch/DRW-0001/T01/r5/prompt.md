# T01 repair（r5）：修 p1 #1 / p1 #2 / p2 #3

你是 repair worker。仓库根，**直接在主路径改**。只修下面列出的问题，不要顺手做 T02/T04/T05/T06/T07/T03，不要重构 `Ledger` 类的成员数量（那是 p2 债务，留给 T03）。

## 0. 输入

- 图纸 `drawings/DRW-0001.md` rev21 / `drawings/DRW-0001.rev21.json` 的 T01 段
- 原合同：`dispatch/DRW-0001/T01/r4/prompt.md`
- 独立评审：`dispatch/DRW-0001/T01/r4/review.md`
- 当前实现：`src/codist/ledger_core.py`、`src/codist/ledger_store.py`、`src/codist/ledger.py`、`src/codist/prd.py`、`tests/**`

## 1. 必须修的三条

### p1 #1 `system.recovered` 能力登记

图纸正文明确：`system.recovered` 只允许 `validator`，**那一行由 T01 的 `ledger_core` 交付，T02 只消费不修改**。

- 在 `src/codist/ledger_core.py` 的 `_CAPABILITIES` 增加 `"system.recovered": frozenset({"validator"})`。
- 补测试（放 `tests/test_ledger_codes.py` 或 `tests/test_ledger.py`）：
  - `allowed_roles("system.recovered") == frozenset({"validator"})`；
  - `Ledger(tmp).append("system.recovered", {"role":"validator","id":"codist.ledger"}, {"kind":"system","id":"ledger"}, {})` 成功；
  - `role=worker` 与 `role=system` 均抛 `CapabilityError` 且 `code == "E_CAPABILITY"`。
- 不要实现 `recover`，不要写 `system.recovered` 事件；只登记能力与测试。

### p1 #2 `HEAD.first_seq` 必须是账本全局首 seq

图纸 D-03：`first_seq`/`last_seq`/`last_hash` 是**账本全局**，`rotate` 只改 `segment`，不改这三个。当前实现把 `first_seq` 写成“链尾段的首 seq”，第二次 rotate 后从 1 变 3，`verify` 反而把符合图纸的 `first_seq=1` HEAD 判成 `E_HEAD_MISMATCH`。

修法（以图纸为准，不要反向改图纸）：

- `_head_from_scan(scanned)`：`first_seq` 取**整条链第一条事件**的 seq（正常账本为 1），`last_seq`/`last_hash` 取整条链最后一条，`segment` 取**最后一条事件所在段**。
- `Ledger.append` 写新 HEAD 时，`first_seq` 保留账本全局首 seq（已有 HEAD 的 `first_seq`，没有则为 1），不要用 current 段首 seq。
- `_cached_last`：不要再用“HEAD 所指段的首 seq == HEAD.first_seq”做判定；改为校验 `HEAD.first_seq == 1`（全局首 seq）与段尾 `last_seq/last_hash`。
- `rotate` 后 `first_seq` 必须保持 1；连续 rotate 两次也不变。
- 同步修测试/夹具里锁死错值的地方：
  - `tests/test_ledger_split.py::seed(split=True)` 的 `first_seq` 从 3 改为 1；
  - `test_append_after_rotate_continues_chain` 里 `head["first_seq"]` 从 4 改为 1；
  - `tests/fixtures/replay/ledger/HEAD.json`、`tests/fixtures/tampered/ledger/HEAD.json` 若不是 `first_seq=1`，改成 1（用 canonical JSON + LF 重写；不要改事件段内容）；
  - 其它断言若把 `first_seq` 当段内首 seq，一并改正。
- 补回归：`rotate` 两次后 `first_seq` 仍为 1，`last_seq/last_hash` 正确，`segment` 指向最后一段。

### p2 #3 陈旧 HEAD 不得让 `last()` 返回旧段尾

当前 `_cached_last` 只验证 HEAD 所指段自洽，不检查它是否**链尾段**；当 archive 有多段、current 为空、HEAD 指旧归档段时，`last()` 返回旧段尾，`append` 写出重复 seq。

- `_cached_last` 必须确认 `HEAD.segment` 是当前最后一段：用 `_segments()` 的最后一个名字比较（不读全部事件）。
- 不满足就返回 `None`，让 `last()` 走慢路径扫描、重建 HEAD、返回真正链尾。
- 补回归：archive 1–2 + 3–4、current 空、HEAD 指 `archive/segment-000001.jsonl`；`last()` 必须返回 seq=4，`append` 得到 seq=5，`verify` 通过。

## 2. 不许做

- 不改 `drawings/`、`prd/`、`docs/`、`ledger/`、`skills/`、`AGENTS.md`。
- 不改 T02/T04/T05/T06/T07 的模块与测试（`plan_model.py`、`plan.py`、`scope_drift.py`、`dsh_bridge.py`）。
- 不做 `Ledger` 类 `type_members` 重构（p2 #4 留 T03）。
- 不给 `LedgerBusy` 新增拒绝码（p3 #6 留债务）。
- 不跑 `git`、不 commit、不联网、不安装依赖；不要用 `|| true` / `; echo` 伪造退出码。

## 3. 收尾

1. 删除测试运行产生的 `tests/fixtures/**/ledger/.lock`（以及任何临时文件）。
2. 跑并记录真实退出码：
   - `python -m unittest discover -s tests -t .`（应 0，条数会比 286 多，记录实际数）
   - `python -m unittest tests.test_ledger_split tests.test_watermark tests.test_layers tests.test_ledger_read tests.test_ledger_codes tests.test_baseline_gate tests.test_prd_register`
   - `python -m codist.ledger rotate --force --root tests/fixtures/replay`（0，空 current 幂等）
   - `python -m codist.ledger verify --full --root tests/fixtures/replay`（0）
   - `python -m codist.ledger verify --full --root tests/fixtures/tampered`（2，首行 `E_SEGMENT_TAMPERED` + 段名 + seq）
   - `python -m codist.ledger`（3）、`python -m codist.ledger verify --bogus`（3）
   - `python -m codist.ledger rotate --force --root tests/fixtures/no-ledger`（2，`E_LEDGER_MISSING`，不建账本）
3. 回执写到执行器 `-o` 指定文件，格式：
   - 结论：completed / blocked
   - 三条修复各自的文件与行、测试名、命令退出码
   - 基线：C-00 旧 245 / 当前全量条数、`baseline-ids.txt` 245 条
   - 改动清单
   - 未解债务：p2 #4、p3 #6（明确写“留 T03/后续”）
   - 最后一行 `T01 repair 回执结束。`
