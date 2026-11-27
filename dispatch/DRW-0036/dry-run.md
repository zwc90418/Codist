drawing_hash: 058569dbd1df9dabc6b7ec223fc75499f4b959bf827a40d8e7d531fbd3c755d8
at: 2026-11-28T00:09:37+08:00
# 干跑结论：rev1 首次注册，单 fix-only 任务、2 个写集文件

## 为什么出这张图

`DRW-0031/T01` 第 6 轮：修完评审 P1 后跑第 2 轮 delta 复审，主通道 5 次产出完整 JSON 全被
`review_lenses._delta` 拒收（原因固定为「旧未结 finding 被替换而不是核对」），备通道固定
`E_FIELD_OUT_OF_RANGE`。收敛路径因此断掉，只能重开新派发走 baseline。
根因是提示词没写「七字段逐字保留」+ 拒收不点名失配字段；两处都在镜头模块，故单开这张图。

## 缺口清单

1. [P2] **`review_lenses.py` 属主是 `DRW-0024`（rev2）**：本图按 DEC-01 移交表在 `handover` 里接手 T01 写权。
2. [P2] **镜头模块只剩 2 行余量（398/400）**：改动要原地替换，不新增整块；不够就先腾，不许格式化压行。
3. [P2] **不放宽校验**：只改报错内容与提示词，七字段比对强度不变，正例必须通过。
4. [P3] **备通道 `E_FIELD_OUT_OF_RANGE` 不在本图范围**：留作单独跟进，本图只保证主通道能收敛。

## 处置

| 编号 | 处置 |
|---|---|
| 1 | 已闭环：`handover` 一条 + 图头说明。 |
| 2 | 已闭环：写进 §3 与 `must_not`。 |
| 3 | 已闭环：写进 §2 第 3 条与 expected `X-03`。 |
| 4 | 已闭环：写进图头「不做的事」，不扩大到通道配置。 |

## 我确认没问题的点

- 只有一个 `fix-only` 任务、2 个写集文件；没有新增 build 任务、没有改 scope/milestone、没有动 ADR/层/边/technology。
- `review.py`、`review_report.py`、`review_debt.py`、`submit.py`、`supervisor_wake.py`、`channel_adapter.py`、`.codist/agents.json` 都在禁改清单里。
- 判据只加「可诊断」与「契约可见」，不放宽：七字段逐字比对强度不变。
