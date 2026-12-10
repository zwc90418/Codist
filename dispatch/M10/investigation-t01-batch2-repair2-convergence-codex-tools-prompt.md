# DRW-0064/T01 Batch 2 Repair 2 不收敛：只读独立调查

你是独立只读调查 worker：`agy / gemini-4-neon-xhigh / effort=xhigh`。工作区为当前 Codist 仓库。**不要修改任何文件、不要写账本或 Git、不要跑测试套件、不要启动嵌套 worker/reviewer、不要推进 T02。** 只做静态文件阅读与文本搜索；完整报告只作为最终回答返回，由督导整理落盘，不要尝试写入任何仓库文件。

本班允许只读文件读取、目录列举、文本搜索，以及只读 Git/文本检查命令（如 `Get-Content`、`rg`、`git diff`、`git show`）。**禁止任何写文件、写账本、Git 写操作、测试套件、探针执行或嵌套 worker/reviewer**。必须实际读取当前源码与测试并给出 file:line 证据；不得只复述督导摘要。

## 1. 背景与权威材料

T01 当前处于 Batch 2 第二次修复 attempt 29：`D-0a2abb892b864a1f82ca2fd54f7d2a62` / `29ed0fda1ad24cf4966a87d86184a9e8`，已以 `propose_pending` 结束。第二次修复裁决是 `dispatch/DRW-0064/T01/adjudication-root-convergence-batch2-repair2.md`（R-13–R-24）。收据第二十节在 `dispatch/DRW-0064/T01/receipt.md`。

上一轮独立复审 `dispatch/DRW-0064/T01/batch2-repair1-independent-review.md` 判 fail（P0=1/P1=9/P2=2）。Repair 2 声称覆盖 R-13–R-24；督导正在复跑，但已独立复现一个仍未关闭的 R-15 边界。按高密度监督规则：同一任务两次修复后仍不收敛，停止原样补丁，先做全局根因与反例封闭性调查；不得直接建议盲开第三轮。

请阅读：

- `dispatch/DRW-0064/T01/adjudication-root-convergence-batch2-repair2.md`
- `dispatch/DRW-0064/T01/receipt.md` 第二十节
- `run/workers/29ed0fda1ad24cf4966a87d86184a9e8/blocked.md`
- `src/codist/drawing_archive.py` 的 `refresh_visible_events` 与四类发布器
- `src/codist/plan_inputs.py`、`prd_registry.py`、`arch_snapshot.py`
- `src/codist/ledger_time_view.py` 的 `visible_prefix`、`compute_write_effective_at`、`prefix_effective_times`
- `tests/test_registration_write_tx.py` 的 `Batch2Repair2Test.test_r15`
- `run/t01-supervisor-verify-batch2-repair2-20261210/probe_unpublished_suffix_leak.py`

## 2. 已复现的未收敛反例（S-07）

督导临时夹具按真实时序构造：

1. seq 1：PLAN rev1，at=`10:00`；seq 2：PLAN rev2，at=`10:05`。
2. 以 rev2 发布当前 plan， published=`M2`。
3. 之后才追加 seq 3：PLAN rev3，at=`10:02`（历史倒序，前缀有效时间被抬到 `10:05`）。
4. 用旧 rev1 调用、`min_cutoff=10:00`、当前钟回拨到 `10:00` 再发布。

实测输出：

```json
{
  "published_before": "M2",
  "published_after_stale_call": "M3",
  "unpublished_rev3_leaked": true,
  "expected": "stale call must preserve M2 and must not leak later seq M3"
}
```

当前 `refresh_visible_events` 只用已发布事件的最大 seq 造 `floor_prefix`，再把 `floor_prefix` 的最大有效时间作为全局时间截止点；后续 seq 的历史倒序事件因此可进入可见前缀。R-15 要求同时满足“已发布前缀不缩短”和“未发布未来后缀不泄漏”，当前实现只解决了前者。

## 3. 调查任务

请先实际读取 `src/codist/drawing_archive.py`、四类发布器、`ledger_time_view.py` 与 `test_r15`，再给出带 file:line 的结论。督导初步认为最小修法可以是：用本次 `committed_prefix` 的最大 seq 作为授权上界 W，用现有投影恢复已发布终点 P；先按原时间截止点 C 取可见前缀并 cap 到 W，再与 P 取并集，最终只发布到两者较大 seq 的连续前缀。请独立评估该算法是否封闭 S-07、并发写者、未来后缀、合法重放与冷启动，不要默认接受。

请从全局视角回答：

1. **根因**：为什么 seq 下界与时间截止点组合会泄漏未发布后缀？这是个别 plan 发布器问题，还是四类共享投影语义的设计缺口？
2. **反例封闭性**：给出最小正确语义。是否需要在投影锁内维护“已发布 seq 上界 + 前缀有效时间下界”二元约束，或采用等价的单调可见前缀表示？说明冷启动、时钟回拨、历史倒序、未来后缀、同 cutoff 多事件、重复发布、隐藏/延期等边界。
3. **合法路径兼容**：新事件首写、可见重放、旧调用 Phase C、并发写者、投影文件丢失/损坏、registry 部分缺失时，正确行为分别是什么？不得通过拒绝所有合法重放来“防泄漏”。
4. **方案 A/B**：至少给两个方案，说明代价、风险、影响文件与测试矩阵；给出推荐。禁止新事件类型、禁止改写历史账本、禁止伪造证据。
5. **全局扫尾**：静态检查 R-13–R-24 是否还有同类“修了一个表象但另一个不变量仍可破坏”的缺口，尤其 R-13 单次取证/豁免重绑、R-16 重复绑定、R-17 过期重放、R-20 确认投影、R-21 早期 ARCH、R-22 单次债务输入、R-24 补档来源。只报告有直接代码证据的问题，不泛泛而谈。
6. **收敛建议**：Repair 2 是否应判失败？下一步应是第三次有界修复、拆分任务，还是需要操作员级取舍？给出明确推荐和理由。

## 4. 报告格式

最终回答包含：

- 首行 `RECOMMEND: A` / `RECOMMEND: B` / `RECOMMEND: STOP`。
- 已证实事实（file:line / 反例）。
- 根因链。
- 方案 A/B + 推荐。
- 反例封闭测试矩阵。
- R-13–R-24 逐项剩余风险。
- 明确的收敛判决。
