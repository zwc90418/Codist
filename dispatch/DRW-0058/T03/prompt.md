# DRW-0058/T03：跨派发 delta 前报选择与连续性校验（REQ-202 / AC-228）

本班职责：实现 `drawings/DRW-0058.md` 的 T03，交付可复核收据。仓库是 codist（施工链工具），先读 `AGENTS.md`、`drawings/DRW-0058.md` 的 T03 段与机器块、`src/codist/dispatch.py`、`src/codist/submit.py`、`src/codist/ledger_shapes.py`、`tests/test_dispatch_events.py`。

## 写集（严格）

- 新建 `src/codist/cross_dispatch_prior.py`（≤400 行，service 层，`ARCH-0001` rev68 已把 `cross_dispatch_prior` 登记为 planned，可施工；转正由督导另行登记）。
- 修改 `src/codist/dispatch.py`（791 → **≤799**，净增 ≤+8）。
- 修改 `src/codist/submit.py`（719 → **≤726**，净增 ≤+7）。
- 新建 `tests/test_m10_cross_dispatch.py`。
- 允许写 `dispatch/DRW-0058/T03/**` 作为回执。

**禁止**：`src/codist/review*.py`（并行图 DRW-0056 的未受理 WIP）、`src/codist/supervisor_*.py`、`src/codist/closure*.py`、`gate_pairing*`、`ledger_store.py`、`evidence_waiver.py`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`prd/**`。工作区里这些文件的未提交改动不是你的，不许动、不许回滚、不许当自己的 diff。

## 功能要求

1. **工具裁定最近报告**：`cross_dispatch_prior` 只读扫描仓库内同一任务（相同 `drawing_id/task_id` 与同一受审束路径）已落盘的正式报告与已验证派发历史，按已验证派发序与轮次确定性算出**最近一份**报告，返回绑定摘要：`path`、`report_sha256`、`answer_sha256`、`dispatch_id`、`round`。绝不修改任何已落盘报告字节。
2. **双反例硬拒**：
   - 调用方显式指定同一任务的**更早**一份报告（非工具判定的最近一份）→ `E_FIELD_OUT_OF_RANGE`，错误里指出工具判定的最近报告路径；
   - 跳过应承接的中间轮次（同派发漏轮，如第 1 轮直跳第 3 轮；或跨派发跳过已落盘的中间派发轮次）→ `E_REVIEW_RECORD_STALE`。
3. **薄接线**：
   - `dispatch.py` 暴露 `select_cross_dispatch_prior(...)` 薄入口，委托新模块；不改既有派发事件形状与 `request()` 行为。
   - `submit.py` 在 `accept_code`（代码受理权威入口）薄调用 `verify_cross_dispatch_prior`/连续性校验；不改 code 三栏与 `exits[]` 业务出口语义。
   - 只读：测试要断言报告文件字节与 sha256 前后不变。
4. **边界**：无前报（首轮）合法；不同任务/不同受审束/不同图纸的报告不得串用；损坏或未验证的派发历史不得被当作前报；同一轮重复报告按确定性规则处理（同轮冲突拒绝，不静默取其一）。

## 测试（必须存在且用例名精确）

`tests/test_m10_cross_dispatch.py`，类 `CrossDispatch`，至少：

- `test_accept_latest_persisted_same_task_report`（C-06 / X-06）
- `test_reject_explicit_older_report`（C-07 / X-07）
- `test_reject_skipped_intermediate_round`（C-08 / X-08）

三个用例必须走真实 `dispatch.select_cross_dispatch_prior` 与 `submit` 核验入口（隔离根 + 真实事件形状），不得只测新模块内部函数；另补边界用例（无前报、跨任务、同轮冲突、报告字节不变）与 `submit` 既有语义不变的回归断言。用仓库既有 fake worker/clock 夹具，整轮离线可跑。

## 证据与收据

- 跑：`python -X utf8 -m unittest tests.test_m10_cross_dispatch`，以及 `tests.test_dispatch_events tests.test_submit_review_report`（既有回归），`git diff --check`。
- 行数：四个文件各自实测/上限。
- `arch check` 现在是红的，但红项是 `gate_pairing_core`/`closure_red_receipt` 未归层（0058/T04 遗留，ARCH rev70 待登记），**不是你的写集**；如实抄红项即可，不要修、不要动 ARCH。
- 不 commit、不改图纸/账本/PRD/ARCH/reviews、不新增事件类型、不自发评审（评审由督导跑）。
- 写 `dispatch/DRW-0058/T03/report-r1.md`：`STATUS: done`，列出改动文件/行号、接口签名、每条测试命令退出码与用例计数、行数、未覆盖边界与理由。若发现既有报告/派发历史形状无法支撑 REQ-202（缺轮次或缺少已验证标记），**不要造字段**：写 `blocked-r1.md` 说清缺口与最小契约补充方案。
