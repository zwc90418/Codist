# B32 astra r3 定向独立调查：未标记 baseline 的直接签发入口

你是只读调查 worker。不要修改仓库、账本、注册表、图纸、评审报告或运行状态；只把完整报告写到 `dispatch/M10/investigation-b32-f06.md`。报告用中文，结论先行，附 file:line 与可复核事实；不得仅重复评审结论。

## 背景

- B32 最终修复已通过 codex `gpt-6.2-sol/high` 交回，astra r3 为 **FAIL，仅 F-06 P1**。
- F-04、F-05 与风险 6.1/6.2/6.3 均关闭；无独立 P0/P2/P3。T02 五文件及累计 bundle/diff 冻结。
- F-06：公开 `authorize_cumulative_bundle` 在 `_staged is None` 且 `producer.cumulative_bundle_sha256 is None` 时仍可签发 `ca-*`。若授权随后丢失，producer 因 baseline 无累计标记而可回退普通 delta，可能覆盖原累计 bundle/diff。
- 按“两轮修复后仍出现新 P1”的既定止损规则，本调查先裁定最小根治，不盲派补丁。

## 必读

- `dispatch/M10/toolfix-b32/astra-r3.md`
- `dispatch/M10/toolfix-b32/design.md`
- `dispatch/M10/toolfix-b32/implementation-r2.md`
- `src/codist/supervisor_bundle.py`
- `src/codist/supervisor_bundle_state.py`
- `tests/test_supervisor_bundle.py`（重点 `_b32_producer`、`_b32_register`、直接签发正例、删除授权回归、`wrap_execute` 与 stage 用例）
- `src/codist/supervisor_wake.py`（只读核对正式时序）

## 调查任务

1. 复现并定位 F-06 的完整事实链：未标记 baseline 如何注册、直接签发、授权丢失、真实 delta 回退、普通发布覆盖。区分热 producer 与 recover producer。
2. 评估 astra 建议“签发入口统一要求已验签 baseline 标记等于待授权摘要”是否足够、是否会误伤正常普通派工或正式 `cs-*` 路径。
3. 检查同一不变量族是否还有第三个入口：构造器直接传 marked baseline、recover、`_wrapped`、测试辅助入口分别能否产生无标记 `ca-*`；给出每个入口的 go/no-go。
4. 比较最小方案：A 只收紧公开签发入口；B 同时在 producer 采纳侧要求标记；C 其它更优且不超行数上限的方案。给出推荐与理由。
5. 给出最小写集、精确函数改动和 ≤400 行约束下的行数预算；不得改 T02 五文件、图纸、账本或 state schema。
6. 给出可执行测试矩阵，必须包含：未标记 baseline 直接签发在创建 `ca-*` 前拒绝；已标记正例通过；正式 `cs-* → wrap_execute → ca` 路径不回归；删除 `ca-*` 后真实 delta 在热/冷 producer 均拒绝；普通无授权真实 delta 仍可发布；跨身份、重放、轮次、门禁与快照隔离不削弱。

## 输出格式

- `结论`：A/B/C 推荐与一句话理由。
- `事实链`：F-06 的精确根因与影响。
- `入口审计`：所有能创建 `ca-*` 的路径及是否必须修改。
- `最小修复设计`：守卫条件、错误码/路径、调用时序不变式。
- `测试矩阵`。
- `写集与行数`。
- `go/no-go`：修完后能否恢复 astra 终审与官方 T02 证据收尾；若还需其它前置条件，逐项列出。
