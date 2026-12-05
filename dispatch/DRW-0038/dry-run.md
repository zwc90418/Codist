drawing_hash: b3576564750b007d8b71dcd868f6afa5bd7211363ec0dccce94b5b5e287d962d
at: 2026-11-28T02:47:00+08:00
# 干跑结论：rev1 首次注册，单 fix-only 任务、2 个写集文件

## 为什么出这张图

`DRW-0028/T02` 第 3 轮把代码与 47 个用例全做绿（`supervisor_preview.py` 392 行、`arch check` 零发现），
跑 baseline 评审时 `codist.review run` 连续 15 次自检失败（`run/channel-probes.jsonl`，2026-11-28 01:17–01:27 +08），
评审报告因此发不出来，worker 只能 `propose(repair)` 停手。实测复现：自检提示词要「只回 OK」，
同一次调用又追加「以一段 JSON 回执收尾」，codex 两个都照做 → 输出文件是「裸文本 OK 换行再一段回执」
→ 严格 `json.loads` 失败 → `receipt_unverifiable`（`terminal=succeeded`、`exit=0`、回执哈希为空）。
这是自检永远判自己失败的死路，而评审通道是 M9 收口的必经环节。

## 缺口清单

1. [P2] **`channel_adapter.py` 属主是既有 io 模块（ARCH rev47 component=agent-channels）**：本图在 `handover` 里接手 T01 写权。
2. [P2] **不许放宽判定**：夹带额外文字仍须判 `receipt_unverifiable`，不得改成容错截取或按行取最后一段。
3. [P2] **备通道不可用是另一回事**：agy 回落因评审提示词超过 30000 字符被拒（REQ-170 的正确行为），本图不扩大范围去改通道配置。
4. [P3] **`tests.test_supervisor_adhoc` 尚不存在**：AC-207 的 case 不能在本图点名，故本图按 REQ-170/AC-196 收口。

## 处置

| 编号 | 处置 |
|---|---|
| 1 | 已闭环：`handover` 一条 + 图头说明。 |
| 2 | 已闭环：写进 §2 第 2 条、`must_not` 第 1 条与 expected `X-01`。 |
| 3 | 已闭环：写进图头「不做的事」，不扩大到 `.codist/agents.json`。 |
| 4 | 已闭环：scope 只挂 `REQ-170`/`AC-196`，三条 case 在 C-03/C-04/C-05 逐条点名。 |

## 我确认没问题的点

- 只有一个 `fix-only` 任务、2 个写集文件；没有新增 build 任务、没有改 scope/milestone、没有动 ADR/层/边/technology。
- `review*.py`、`channel_probe.py`、`supervisor_wake.py`、`.codist/agents.json` 都在禁改清单里。
- 判据只加「提示词与回执契约一致」，不放宽：回执解析与终态判定强度不变。
