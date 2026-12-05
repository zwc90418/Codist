# 授权特例：PRD rev38 的首签是 agent（2026-11-25）

## 事实

- PRD rev38 由前任督导（agent）代签：`prd.registered` **seq 414** 记
  `confirmed_by=agent`、`confirmed_at=2026-11-25T01:04:29+08:00`；
  `confirmation.authorization = "operator@2026-11-24:PRD rev38 代签授权"`。
  （同版重签历史：seq 412/413 两条 `prd.resigned`，成因是两条 statement 超 300 字被
  `E_FIELD_OUT_OF_RANGE` 挡下后压到 238/259 字重签，属正常审计噪声。）
- 操作员 2026-11-24 显式授权前任督导代签 rev38，范围仅本轮 M8C 收敛：
  `REQ-170`（零行为抽模块与 T04b 归档）、`REQ-171`（`M8C-CONVERGENCE` 收口条款）
  与 `AC-196/197`；证据链 `dispatch/M8/REPAIR-03/R05D/report.md` 与 `receipt.md`。
- 账本 append-only：seq 414 不可改写；把文件里的 `by` 改成 `operator` 会与事件不一致
  （`E_IDENTITY_UNAUTHORIZED` / 注册不一致），**不追改、不伪造**。

## 处置（R06 绿基线，2026-11-25 接任督导）

- 保留 seq 414 的 agent 首签，不回写。
- `tests/test_artifact_review.py` 的两条 operator 签名断言对 **rev38** 显式放行
  `agent`，并引用本文件；`rev29 / rev32 / rev35 / rev36 / rev37` 的历史豁免不变。
- **rev39 起恢复常态：`--by operator --authorized-by <授权串>`**（仓库既有口径，
  见 rev33 的零内容重落版）。接任督导按 `dispatch/M9/HANDOVER-GO.md` 执行：
  `operator@2026-11-25:supervisor-handover#PRD39`。

## 为什么不是"重签 rev38"

重签只能新增一条 `prd.resigned` + 一条 `prd.registered`，seq 414 那条 agent 事件
仍在账本里，签名断言照样看到它；且重签会改动已注册版本的 `confirmation`
（`prd_hash` 由 `revision` 决定不变，但事件的 `confirmed_by` 语义会被历史污染）。
waiver + 测试分支是 rev29/32/35/36/37 已经用过的同一手法，代价最小、审计最清楚。

## 授权来源

`operator@2026-11-24:PRD rev38 代签授权`
（当次授权、不跨 revision 复用；见 `dispatch/M8/OPS-LOG.md` §31 末条与 §34）
