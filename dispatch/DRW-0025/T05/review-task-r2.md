# 独立复审（第二轮）：DRW-0025 / T05

只读：不改文件、不跑测试、不写账本。中文。

上轮结论 `dispatch/DRW-0025/T05/review-r1.md` = `fail`（P0=0/P1=5/P2=2）。
施工方声称全部修完，处置表在 `dispatch/DRW-0025/T05/report.md` 的「评审 R1 处置」，
证据在 `dispatch/DRW-0025/T05/run/22..30-*.out`。

## 本轮逐条核对（读代码与断言，不要只信自述）

1. **P1-1 门禁自证**：督导是否**真的自己复跑**注册命令并用真实退出码判定？worker 谎报 exit=0 的负例是否让任务不推进？
   注意确认：「复跑」不是把 worker 的 `gate-results.json` 再哈希一遍。
2. **P1-2 迟到信封**：无本地 `active` 时每个 tick 是否仍扫 `run/inbox/*.done.json`？
   「启动无信封 → 下一 tick 到达 → 推进」的用例是否真的存在且断言了推进动作？
3. **P1-3 DSH 未确认终止**：是否不再拿督导自身 PID 当远端存活证据？重启后是否暂停而非并发重派？
4. **P1-4 无关 note 误暂停**：禁写判定是否只看 worker 可写集（账本只允许本任务相关追加）？
   对照用例是否让「无关 note」单独走到完工。
5. **P1-5 暂停时的静默监督**：`wake_packet.json` 存在时是否仍做 stall 监督与回收？用例是否覆盖「软预算后静默至 300s → 回收并切组」？
6. **P2-1 旧通道 `timeout_s=None`**：是否改用生效超时而不是放宽 `ledger_shapes`？
7. **P2-2 `conclusion=fail`**：是否先分流阻断 finding 到 `repair`，并把任务目标带进 wake packet？

新引入问题只按同一判据记（必须能引用 T05 `expect`/`must_not` 或 `AC-200`/`REQ-174` 原文），
引用不上的标 `"scope": "advisory"`。

## 输出

分级正文 + 末尾：

```json
{"verdict": "pass|pass-with-notes|fail", "p0": 0, "p1": 0, "p2": 0, "p3": 0}
```
