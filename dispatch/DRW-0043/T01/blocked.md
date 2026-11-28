STATUS: blocked

DRW-0043/T01 · D-6af9b8ac722543abad3471fb12e4ebc3 · Run 34962dc12aff4c9983da66689a6766c6

开工前核对全部 8 条 P2 与既有回归断言，发现 `F-32-01` 的终态优先序要求与既有断言及 `must_not` 存在直接矛盾，无法在不违背图纸约束的前提下同时满足。本会话未改动任何源码、测试、账本、图纸、注册表或 Git 状态，未写 `report.md`，未宣布验收，按规矩提出 `propose(repair)` 待督导裁决并升版图纸。

## 阻塞点（规格与既有断言直接矛盾）

1. **`DRW-0043/T01` 要求（`X-03` / `D-02` / `steps[1]` / `done_when.fail`）**：
   - 同 ID 的 `closed` 与随后提交的合法 `waived` 必须按 `closed < waived` 取高并保留 `waiver`（授权与到期时间）；失败判据明文写明「同 ID 的合法 waived 仍被先落盘的 closed 覆盖」。
   - `reviews/D-ceeceaf88bb5441ab4a155183bce215a.json` `F-32-01` 复现步骤：从同一 `open` 行开始，让 `add_rows` 读到旧快照后暂停，另一写者执行 `close_p2`，再恢复前者提交同 ID 的合法 `waived` 行；要求最终为 `waived` 并保留 `waiver`。
2. **既有断言与 `must_not` 的硬约束**：
   - `tests/test_review_debt_dispute_atomic.py:186-193`（`Atomic.test_dispute_before_lock_is_observed` 中的 `P2-0004`）执行了与 `F-32-01` **完全相同**的交错序列（`add_rows([_row("P2-0004", status="waived", waiver=waiver)])` 在 `_flock` 前暂停 + 并发 `close_p2("P2-0004")`），并逐条断言相反结果：
     - 第 189 行：`_status_of(self.root, "P2-0004") == "closed"`；
     - 第 190 行：`"waiver" not in row("P2-0004")`；
     - 第 191–193 行：`closure_gate(self.root, now="2027-01-01T00:00:00+08:00")` 不得包含 `"P2-0004"`（若 `P2-0004` 变为 `waived` 且 `expires_at="2026-12-01T00:00:00+08:00"`，该门禁会因豁免到期而报错）。
   - 该既有断言源于此前独立评审发现 `reviews/D-28e341c7de5e4d88940e643858394bb9.json` `F-02`（P2：`BREAK_API_CHANGED`，指出「并发登记可以把刚修复的 `closed` 行覆盖为 `waived`；豁免到期后，已修复的债务会重新阻塞收口」），`DRW-0033/T01` 据此在 `src/codist/review_debt.py:147,1431` 将 `closed` 与 `waived` 同列为 `3` 并禁止已清行被覆盖。
   - 同时 `DRW-0043/T01` `must_not` 明令「**不得删除或弱化既有断言，只许新增用例**」，`D-04` 亦规定「只新增用例」。
3. **矛盾结论**：
   - 按 `DRW-0043/T01` 实现 `closed < waived`，则 `tests/test_review_debt_dispute_atomic.py:189/190/193` 三处既有断言必然失败（`C-02` / `C-05` 无法转绿）；
   - 修改这三处既有断言则直接违反 `must_not` 与 `D-04`；
   - 保留现状（`closed` 胜出）则直接违反 `X-03`、`D-02`、`steps[1]` 与 `done_when.fail`。

## 附带预检发现（非阻塞，供 rev2 同步确认）

- **`F-32-03`（稳定路径单次读取）已落地**：`src/codist/review_debt.py:1175-1179` 已由 `DRW-0035/T01`（commit `a290a76c`）实现无 WAL 单读快路径；当前代码对稳定无 WAL 债表执行 `p2_document` / `ledger_close._read_p2_cached` / `closure_gate` / `p2_problems` 实测均为 `read_text=1`、`json.loads=1`。后续只需在 `tests/test_p2_debt_single_read.py` 追加真实 `read_text` + `json.loads` 双计数断言并在 `F-06` 改动中保持单读不退化（其余项 `F-05`、`F-06`、`F-32-02`、`D-5c37a92c` `F-01` 在改实现前均会按预期触发 `C-01` 红证）。
- **`src/codist/review_debt.py` 棘轮余量**：当前 `1988 / 1988` 行（`arch/ratchet.json` 零余量），后续施工需同步精简内部重复代码以保持 `<= 1988` 行。
- **`tests/test_p2_debt_concurrency.py` 只读兼容点**：该文件第 81/110/193/229/255 行 patch 了单参数 `review_debt._read_p2_tolerant(root)`，修复 `F-32-02` 传播 `E_LEDGER_BUSY` 时需保留该调用点以确保只读回归零改动通过。

## 申请

propose(repair)：请督导裁决同 ID `closed` 与合法 `waived` 的权威合并口径并升版 `DRW-0043`（rev2）：
- **方案 A（采用 `closed < waived`，维持 `F-32-01`）**：在 `DRW-0043` rev2 的 `D-04` 与 `must_not` 中明确授权更新 `tests/test_review_debt_dispute_atomic.py:186-193` 中被取代的 `P2-0004` 既有断言（并写明覆盖 `D-28e341c7` `F-02` 的旧口径）。
- **方案 B（采用 `waived < closed`，永久修复优于有时限豁免，维持 `D-28e341c7` `F-02` 语义）**：在 `DRW-0043` rev2 中把 `X-03` / `D-02` / `steps[1]` 改为双向对称的 `waived < closed`（无论先 `closed` 还是先 `waived` 均收敛为 `closed` 并剥离 `waiver`，消除顺序依赖，同时保留 `tests/test_review_debt_dispute_atomic.py:186-193` 全部既有断言）。
