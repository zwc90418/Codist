# C10-M7 · DRW-0020/T03 r2：直写门禁 + 旧三事件断言

T03 主路径已落地（Events 7 项、Budget 4/5、AC-171 4/5），阻塞只剩两项，本轮只修它们。

## 1. 账本直写门禁（允许 `ledger_store.py`）

- `Ledger.append` 在 `validate_payload` 之后、真正写行之前，读取**已验证**前驱事件，调用 `ledger_core` 的纯判定（不要 import `worker_runtime`，避免环）。
- 新规则：`dispatch.ended` 必须存在同一 `dispatch_id` 的 `dispatch.started`；否则入口拒（`E_SEGMENT_TAMPERED` 或已登记的冲突/输入码），不写行、不写 HEAD。
- `dispatch.started` 同 id 最多一条；`dispatch.deferred` 不写 started/ended。
- 保留 `dispatch.end` 的服务层判定；直写 `Ledger.append` 也必须被同一条规则挡住（AC-171/c1）。
- 性能不必优化到 O(1)，但不能绕过 verified 读取；锁内读前驱不得递归加锁。

## 2. 旧生命周期断言迁移（允许改既有测试）

允许修改：

- `tests/test_worker_contract.py` 的 `Stage.test_c4`、`Stage.test_supervisor_stage_and_legacy_spec`；
- `tests/test_dispatch_events.py` 的若干旧两事件断言；
- T03 的 `Events` / `Budget` 如因新规则需要微调，但不得放宽 c1…c5。

要求：

- 所有新派发按 `requested → started → ended` 三事件断言；耗时锚点改为 `started.at → ended.at`，不再用 requested。
- 同 id 在 runner 运行中再次 `once`：已有 started 应判 conflict/duplicate，不能先执行成功。
- 时钟倒序用例用足够的三次时钟点，并先创建账本段再读。
- 历史两事件 `D-legacy-pair` 只读回放，不补 started、不重算耗时、不新增事件。
- 不允许把“缺 started 的 ended”断言删掉或改成 warning。

## 3. 预算配置

`round_budget` 按 `worker_type` 取上限；本仓没有外部配置源时，用 `worker_runtime` 的只读常量表，至少四类都 2 分钟，并在收据写明“模块常量、非墙钟”。超时按该轮上限耗尽；三轮独立；重试/变更预算不抵扣。

## 4. 验证

- `python -m unittest tests.test_worker_contract.Events tests.test_worker_contract.Budget` → 0
- AC-171/c1…c5 逐条 → 0
- `Stage`、`Types`、`PromptDocs`、`tests.test_dispatch_events`、`tests.test_skills_inventory`、`tests.test_m6_review` → 0
- 不跑全量；不跑 `arch check`

证据 `run/06-r2-*.out`，更新 receipt/blocked。只改上述文件 + `worker_runtime.py`、`dispatch.py`、`ledger_core.py`、`ledger_shapes.py`、T03 材料；不写 Git/注册。末尾 `STATUS: done|blocked`。
