# DRW-0058/T03 · r2 复评（只审 carbon-r1 那条 P1 的修复）

只读评审。不改文件、不写 Git、不碰账本。允许 `git diff`、读文件、**纯内存调用**生产函数。
如果本沙箱没有可写临时目录（`No usable temporary directory found`），**不要因此判 fail**：改用内存构造事件与报告做等价复现，并在结论里说明「未实跑」。

## 背景

`carbon-r1.md` 判 fail，P1 一条：同一派发在 `requested` 与 `started` 两个时点选出不同前报，导致派发侧给出的绑定被提交侧拒绝。
根因是 `_dispatch_order` 只收「已 started/ended」的派发，当前派发未 started 时 `_latest_before` 的 `limit` 变 `None`，退化成全库最新。

r2 改法（`dispatch/DRW-0058/T03/report-r2.md`）：`_dispatch_order` 同时返回 `requested`（全部请求，含未启动）与 `order`（仅已启动），
`_latest_before(publications, order, limit)` 的 `limit` 改用**当前派发的 `requested.seq`**。

## 判据

**P1-1 时点无关**：对同一派发，分别在「仅 requested」与「requested+started」两种事件集下调用
`select_cross_dispatch_prior`，两次返回的 `(path, report_sha256, dispatch_id, round)` **必须逐字段相等**，
且都等于「该派发之前最近一个已启动派发的最近轮次」。请独立构造（A、B、C 顺序请求，A/C 有报告，B 未启动）。

**P1-2 候选仍限已启动**：未启动派发的报告不得被选为前报（即使它已在 `reviews/` 里有文件）。

**P1-3 不越界**：前报只能来自**当前派发之前**（按 requested 序）的派发；当前派发之后的派发报告绝不能入选。

**R1 原三条判据不退**：c1（选最近并绑定四元组 + 报告零改动）、c2（显式更早 → `E_FIELD_OUT_OF_RANGE` 且消息点出工具判定值）、
c3（同派发跳轮、跨派发跳中间轮次 → `E_REVIEW_RECORD_STALE`）仍然成立。

**R2 边界**：新模块仍 ≤400 行；`dispatch.py`、`submit.py`、`src/codist/review*.py` 与本轮前字节一致（施工方称已用 SHA-256 核对 16 个文件）。

**R3 不削断言**：新增用例 `test_selects_same_prior_before_and_after_dispatch_started` 是否真的锁住「两次四元组相等」，
不是只断言「都不为 None」。

## 交回

逐条结论 + `文件:行`；最后一行 `VERDICT: pass | fail`（fail 列 P0/P1）。
