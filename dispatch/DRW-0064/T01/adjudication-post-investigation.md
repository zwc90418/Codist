# DRW-0064/T01 rev3 第二次独立调查后的 D-1–D-3 裁决

## 结论

采纳第二次独立调查 [`investigation-t01-repair-recurrence.md`](../../M10/investigation-t01-repair-recurrence.md) 的方案 A，但不把调查建议当作自动命令：AC-236、C-01–C-08、r6–r21 已确认契约与四禁区均不变。本裁决不是受理，也不直接派下一轮；下一轮必须先按本裁决同步 `task_guidance.md`，再只派一次有界结构补救。

当前证据已把 r21 的 38 项兼容失败归因：**33 项在 T01 前工作树基线同样失败，5 项为旧测试/夹具迁移，未发现这 5 项中的生产行为回归**。基线重建与逐项对比见 [`run/d3-compat-baseline-manifest.json`](run/d3-compat-baseline-manifest.json) 与 [`run/d3-compat-comparison.json`](run/d3-compat-comparison.json)。

## D-1：AST 门改为“源点封闭 + 汇点扫描辅助”

**裁决：采纳，但比调查建议更严格。**

1. AC-236/c3 原文不变：生产代码仍只允许 `ledger_time_view.py` 比较事件时间与时钟；现有汇点 AST 扫描必须继续零越界。
2. 新增源点封闭登记：在 `tests/test_ledger_time_view.py` 建立精确登记表，枚举非所有者模块中把事件时间字段解析为可比较值的调用点，以及所有写者时钟入口（`legacy_stamp` / `append_planned` / `write_time` / `gate_time` / `gate_view`）。登记项以 `(path, function, expression)` 为身份，测试要求枚举集合与登记集合**完全相等**并钉死数量；多一处、少一处都失败。
3. 现有汇点扫描保留为辅助门，不再用“继续补语法分支”作为完备性证明。没有生产实例的合成语法形态不再逐条开修复轮；真实生产越界仍必须修。
4. 必须新增 `test_every_ledger_write_site_is_registered`、`test_event_time_sources_are_registered`，并保留 `test_single_time_comparison_owner` 的正反例与 doctor 告警断言。

## D-2：F/K 族移出 T01 交付本体，但基线回归仍阻断

**裁决：F（崩溃一致性）与 K（副作用顺序）不是 REQ-210 / AC-236 的交付本体，登记为独立缺陷，不在本轮 T01 内继续扩修。**

- T01 的验收范围仍是 REQ-210 / AC-236、C-01–C-08、写入口矩阵与本裁决的兼容归因；不缩 AC、不免 P2、不改 REQ-39。
- “移出”只表示不在时间契约补救轮里继续修 `start_dispatch` / adhoc 的既有崩溃一致性与副作用顺序缺陷，**不表示允许比 T01 前基线更差**。任何新增 F/K 回归仍阻断本轮。
- 独立缺陷登记进 `dispatch/M10/defect-log.md`，后续另走合规修复路径；本轮不得借 D-2 删除已有 finding、跳过回归或把真实 P1 改记成基线。
- 若下一次官方评审的 P1 全部落在 F/K/L 族，按调查 §9.3 停止 T01 补丁循环，由督导按独立缺陷路径处置，不再在原模块逐条开轮。

## D-3：38 项兼容失败的基线归因

### 证据方法

- 当前树：复跑 r21 记录的四组命令，输出见 [`run/d3-compat-current/`](run/d3-compat-current/)。
- 基线：从 `2246982d25847e6772893d561e75bcba52f85963` 只读导出；裸提交缺少 T01 前已存在的未跟踪 `supervisor_resume.py`，三组无法导入，故不把裸提交结果当基线。按 T01 前真实工作树状态，叠加以 SHA-256 核验的 DRW-0059/T02 与 DRW-0063/T01 预交付快照后复跑，输出见 [`run/d3-compat-baseline/`](run/d3-compat-baseline/)。
- 对比结果：当前 38、基线 33、共同 33、新增 5、消失 0。逐项名单见 [`run/d3-compat-comparison.json`](run/d3-compat-comparison.json)。

### 分类与处置

| 类别 | 数量 | 处置 |
|---|---:|---|
| 基线共同失败 | 33 | 既有债，不是 T01 回归；保留原失败清单，任何新增或变化均阻断。 |
| `test_cold_start_does_not_use_local_pid_as_remote_termination` | 1 | 测试迁移：T01 把 `_probe_pid` 辅助函数内联，生产仍调用注入探针、归一化状态并抑制 `OSError/OverflowError`；测试仍 patch 旧辅助函数。禁止改 `tests/test_supervisor_wake.py`，登记为测试迁移债。 |
| `test_drained_without_write_authority_rejected` | 1 | 语义迁移：夹具插入 `NOW+500s` 的未来 `task.activated`，旧逐条过滤仍允许 `NOW+72s` 后缀；AC-236 连续前缀正确封锁该后缀。登记为测试迁移债。 |
| `test_report_has_three_columns`、`test_t12_input_identity_and_counterexamples`、`test_t13_snapshot_and_seven_counterexamples` | 3 | 语义迁移：夹具在已写入较晚事件后把时钟回拨，旧逐条过滤允许时间旅行；连续前缀正确隐藏回拨点之后的事件。登记为测试迁移债。 |

**D-3 裁定：**

1. 上述 5 项不判为生产缺陷，不作为 T01 回归计数；但不得删除、skip 或改弱断言。
2. 这 5 项测试均不在 T01 本轮写集或属禁改路径，本轮不扩图、不改这些测试；登记为独立测试迁移债，owner=supervisor，到期=M10B 收口前。迁移必须保留原安全断言，并显式覆盖未来屏障/回拨/新 patch 点。
3. 本轮兼容验收口径是：四组失败集合必须与本裁决名单逐项一致（38 项），不得新增、不得变化、不得用环境差异解释。出现任何额外失败即阻断。
4. 基线共同 33 项继续按既有缺陷债处理，不在 T01 内批量修。

## 下一轮唯一有界结构补救（方案 A）

完成本裁决与 guidance 同步后，只派一次结构补救，不逐条开修复轮：

1. **先加测试并确认红**：写入口登记表、四种时序矩阵、`task.activated` / `task.completed` / `task.accepted` / `dispatch.ended` / `review.requested` / `task.blocked` 重入用例；在当前 r21 代码上必须先红。若不红，停止并报告走读与实测不一致。
2. 在现有模块内实现 `classify_suffix`、`Ledger.gate_view`、统一 `_verify_no_drift_check`；物理后缀只按三分法处理：无关放行、同键事实零追加延后、相关事实否决。
3. 写入口登记表 × 时序矩阵覆盖调查 §8.1 列出的入口；锁内读钟至多一次、门时等于盖章、拒绝零追加、重入零追加且不重复跑门禁。
4. 只改调查 §7 列出的现有写集文件；不新建模块，不改禁改路径，不把多语句塞进一行，不搬去无关模块。
5. 复跑 C-01–C-08、矩阵、源点登记、D-3 四组兼容归因、`arch check` 与行数门；保存真实输出。
6. worker 不请求宿主评审。全部全绿后由督导只跑**一次**官方 HostReview；止损按调查 §9.3 执行。

## 边界

- 不恢复 `commit_time` 推高或 `_timed_events`，不加 force/环境变量/测试开关，不删 case，不加 skip/expectedFailure。
- 不手改账本、注册表、图纸机器块或正式评审报告；不写 Git。
- D-4（增量评审）不采纳；最终仍按操作员要求只跑一次官方 HostReview。
- T01 正式 accepted 后仍须立即执行逐任务 GitHub 同步，再开 T02。
