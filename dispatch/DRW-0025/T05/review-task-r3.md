# 独立复审（第三轮）：DRW-0025 / T05 —— 只核 3 条

只读：不改文件、不跑测试、不写账本。中文。

`dispatch/DRW-0025/T05/review-r2.md` = `fail`（P0=0/P1=2/P2=1）。施工方（agy）已修，处置在
`dispatch/DRW-0025/T05/report.md` 的「评审 R2 处置」，证据 `run/31..34-*.out`。

## 只核这三条

1. **P1-1**：验收时是否**只复跑 green 步骤**；red 步骤是否改为核验历史失败证据（文件存在、SHA-256 与记录一致、
   退出码符合非零期望、mtime 早于实现落盘）；缺证据/不一致是否唤醒 `red_evidence_missing` 而不推进。
   请特别确认：**没有**再把 red 步骤当完工门禁复跑（否则同命令的 C-01/C-02 会互相打架）。
2. **P1-2**：账本漂移是否按「与本任务相关的事实」判定——允许无关 `note.recorded`/`note.closed`/`arch.registered`/
   `review.*`/其它任务事件；拒绝本任务 `task.*`、本 `dispatch_id` 的 `dispatch.*`、本任务 `proposal.*`、活动图纸 pin 变化。
3. **P2-1**：连续静默计数是否**持久化**（`run/supervisor/stall.json`）并在新建 `WakeService` 后接着计数；
   两组连续静默是否达阈值唤醒而不是无限切组。

新引入问题只按同一判据记（能引用 T05 `expect`/`must_not` 或 `AC-200`/`REQ-174` 原文），引用不上标 `advisory`。

## 输出

分级正文 + 末尾：

```json
{"verdict": "pass|pass-with-notes|fail", "p0": 0, "p1": 0, "p2": 0, "p3": 0}
```
