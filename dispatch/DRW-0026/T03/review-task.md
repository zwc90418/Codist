# Code Review Request (Round 1): DRW-0026 T03 — 四层投影删缓存重算逐字节一致（集成收口）

你是只读独立代码评审者。**严禁修改任何文件，严禁运行测试套件（`unittest`/`pytest` 会挂死）**；只阅读源码、测试、图纸与 PRD 并审查本次 DRW-0026/T03 的实现与测试是否完整满足合同。

## 1. 评审范围与变更清单

- 图纸与合同：`drawings/DRW-0026.md`（T03 `steps[]`/`expected`/`must_not`/`W-04`/`EP-03`/`D-01..D-03`）、`dispatch/M9/DRAW-M9B/DRW-0026.draft.md`（rev2 草稿，含 `ledger_close` 拆分）、PRD `PRD-0001` rev40 `REQ-169` / `AC-195` (`c3`)。
- 本轮修改文件（仅写集内）：
  - `src/codist/ledger_view.py`（399/400 行，`service` 层）：新增 T03 交付权威符号 `FourTierRebuild`（`build` / `rebuild_all`），抽取 `_project_tier`，令 `build_tier`（及 CLI `codist.ledger view --tier 1..4`）统一经 `FourTierRebuild.build` 调度四层投影；通过合并顶层辅助函数间多余空行保持 ≤ 400 行，L1/L2 逻辑零语义变更。
  - `tests/test_ledger_query.py`：新增 `_make_close_workspace(..., rotate_mid=False)` 多段归档夹具开关，并追加 T03 点名的两个测试方法：
    1. `LedgerQuery.test_view_tiers_3_and_4_and_rebuilds_all_tiers`（`C-01` 先红后 `C-02` 绿，`EP-03` / `AC-195/c3`）：覆盖 `stage=close` 多段归档 + 七类欠账夹具、CLI 真实生产路径走 `FourTierRebuild.build`、`rebuild_all` 校验与非法参数拒收、删 `ledger/HEAD.json` 重算四层逐字节一致（含 UTC vs `+08:00` 同刻、子进程复核、二次 rotate 后 `current.jsonl` 0 字节且删 `HEAD.json` 重算逐字节一致、L1/L2 不读 L3/L4 隔离断言与零写盘）、以及活跃（非 `close`）多段夹具 L1–L3 删缓存一致且 L4 拒收退出 3。
    2. `LedgerQuery.test_tampered_ledger_rejected_across_all_tiers`（`C-03` / `W-04` 负例）：在 `stage=close` 多段归档夹具中先证全部 5 入口（`view --tier 1..4` 与 `query`）篡改前 exit=0，再逐一验证 6 种篡改形态（删 `HEAD.json` 后篡改归档段负载 + 子进程五入口复核、删归档段中间行造 seq 空洞、删归档段、篡改 `current.jsonl` 负载、尾部拼接破损 JSON、保留 `HEAD.json` 截断 `current.jsonl` 尾行）在全部 4 层 + `query` + `FourTierRebuild.rebuild_all` 均 fail-closed 返回 `E_SEGMENT_TAMPERED`（exit=2）、stdout 为空、零写盘、且不打开任何受管债务表或归档正文。
- 写集内未改动但参与联合审视的既有文件：
  - `src/codist/ledger_query.py`（392/400 行）、`src/codist/ledger_close.py`（387/400 行）、`src/codist/ledger.py`（140/400 行）。
  - `tests/test_ledger_view.py`（未改动；既有 `test_excludes_closed_items_and_higher_tiers` / `test_dispatch_inlines_l1_and_only_active_l2` 已将旧版 `--tier 3` 越界探针升级为 `5`，保留全部 L1/L2 隔离与非 close 拒 `--tier 4` 断言）。

## 2. 重点核查点

1. **AC-195/c3 与 DRW-0026/T03 `expected` / `must_not`**：
   - `stage=close` 夹具下 `ledger view --tier 3` 与 `--tier 4` 是否均可调；
   - L1–L4 删缓存（含 `ledger/HEAD.json`）后经既有 `ledger_store` 跨段校验重算是否各自逐字节一致且零写盘（不重建 `HEAD.json`、不落盘第二套真值）；
   - `FourTierRebuild`（`build` / `rebuild_all`）是否存在边界缺陷（如参数校验、跨层隔离、缓存/时钟确定性、失败顺序、与 `build_tier` 的一致性等）；
   - `W-04` 负例：篡改事件链在四层 + `query` 是否全部 fail-closed 报 `E_SEGMENT_TAMPERED`（exit=2），无部分或伪造输出；
   - `tests/test_ledger_view.py` 是否仍完整满足判据 4（尤其检查 `help_result.stdout` 断言 `{1,2,3}` vs 图纸 D-03 `{1,2,3,4}` 口径及 L1/L2 隔离断言）；
   - 四个生产文件行数是否全部 ≤ 400、无循环折叠开关、无触碰禁写集、架构分层（R1–R22）合规。

## 3. 输出要求

- 每条 finding 必须标明级别（`P0`/`P1`/`P2`/`P3`）、精确 `file:line`，**并引用图纸 `expect`/`must_not` 或 PRD `AC-195` 的 `c3`（及对应架构纪律编号）**，给出可复现路径。
- 若发现既有 `tests/test_ledger_view.py` 虽在图纸 D-03 提及但不在本轮派工写集内的问题，请明确区分是否属写集外遗留。
- 末尾必须给出汇总计数：`P0=<n>, P1=<n>, P2=<n>, P3=<n>`。
