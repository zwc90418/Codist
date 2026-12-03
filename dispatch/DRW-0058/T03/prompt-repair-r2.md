# DRW-0058/T03 修复 R1：关闭评审 4 P1 + 4 P2

先读 `dispatch/DRW-0058/T03/astra-r1.md`。只改写集：`src/codist/cross_dispatch_prior.py`、`src/codist/dispatch.py`、`src/codist/submit.py`、`tests/test_m10_cross_dispatch.py`、`dispatch/DRW-0058/T03/**`。不许碰 `review*.py`（0056 并行 WIP）、`supervisor_*.py`、`closure*`、`gate_pairing*`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`prd/**`。

## 行数预算（操作员已批 50% 棘轮，写清楚即可，不要再为省行压成一行）

- `cross_dispatch_prior.py` ≤600（现 388）
- `dispatch.py` ≤900（现 796）
- `submit.py` ≤800（现 725）
- 测试文件不限，但保持可读。

## P1（必须关闭）

1. **前报绑定不能由提交方事后补填。** 现在核验从 `submission` 取 `prior_review`/`cross_dispatch_prior`，C-06 本身就是反例：D2 报告是 baseline，测试事后补摘要仍 `accepted`。改为：**派发准备时**由工具把最近前报绑定写进本轮已持久化运行证据（`dispatch-runs/<dispatch_id>.json` 或等价 spec，不改账本事件形状），受理时从该运行证据读取并与工具按已验证历史重算的最近报告五字段摘要逐项比对；提交里的同名字段只能作断言对象、不能作事实来源。C-06 改成拒绝用例，另补“派发真正绑定后受理通过”的正例（走真实 `dispatch.select_cross_dispatch_prior` + `submit.accept_code`）。
2. **公开入口不得接受调用方可注入的历史。** `_load_events(events=...)` 让调用方删掉中间派发（磁盘有 D1、D2，传删掉 D2 的序列并显式指定 D1）即可改变结论。公开 `select_prior`/`verify_prior_continuity` 必须自己从已验证账本读取；`events=` 收为私有/仅测试参数（名字带下划线或显式 `_test_events`），并补“磁盘有 D2、调用方漏 D2 仍拒绝”的反例。
3. **半截派发不能取得“当前派发”资格。** 只有 `requested` 无 `ended` 的 `D-half`，磁盘却有正式报告；把 `dispatch_id="D-half"` 传入就能选中。分别记录“当前派发序号”和“有资格贡献前报的派发”，后者必须 `started`/`ended` 完整（按现有事件形状判定），用现有夹具补断言。
4. **按适用契约启用，不得无条件改变旧任务受理条件。** `accept_code` 现在对所有代码任务调用新核验；真实督导/裁决入口的提交没有前报字段，M10A/首图任务再次受理会被 `E_REVIEW_RECORD_STALE` 误伤。改为仅对“任务图纸声明 REQ-202”或“派发运行证据里带了跨派发绑定”的任务启用；旧任务与无前报首轮必须按原语义受理。用真实 `supervisor_wake`/`supervisor` 构造的提交形状分别覆盖：① 旧任务（无绑定）照常 accepted；② REQ-202 任务缺绑定被拒；③ 绑定与工具重算不一致被拒。

## P2（能关就关）

1. 正式报告按文档 schema/类型/候选收据识别，不能只看文件名后缀，否则 `reviews/RV-d2.review.json` 被当损坏、后续无法选择。
2. 核验到受理落账之间的竞态：把核验得到的绑定摘要带到受理边界复核一次（前报被替换或新轮次出现则拒绝/重试）。
3. `DispatchError` 透传结构化 `code`，C-07/C-08 直接断言 `exception.code` 而不是搜文案。
4. 五键齐全但 `prior.path=null` 时不得 `AssertionError`，显式按 `E_FIELD_OUT_OF_RANGE` 拒绝并覆盖公开受理入口。

## 证据与收据

- 测试：`tests.test_m10_cross_dispatch`（含新增三类正反例）、`tests.test_dispatch_events tests.test_submit_review_report`、`tests.test_code_bundle tests.test_m10_gate_consistency` 全绿；`git diff --check` 0。
- `arch check` 的红项只允许既有 `gate_pairing_core`/`closure_red_receipt` 未归层与本任务行数增长（督导将用 ARCH 升版结算，不要动 ARCH、不要自己补 allocation）。
- 不 commit、不改图纸/账本/PRD/ARCH/reviews、不自发评审。
- 写 `dispatch/DRW-0058/T03/report-r2.md`：`STATUS: done`，逐条 P1/P2 对应改动与断言名、行数、命令退出码。放不下则 `blocked-r2.md` 写清缺口，不许删断言或放宽判据。
