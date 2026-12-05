# 授权特例：PRD rev37 的首签是 agent（2026-11-23）

## 事实

- PRD rev37 由督导（agent）代签，`prd.registered` seq325 记 `confirmed_by=agent`，
  `confirmed_at=2026-11-23T02:33:17+08:00`。
- 操作员于 2026-11-23T01:45+08:00 授予 M8 夜间全链代签：
  `operator@2026-11-23T01:45+08:00:M8 夜间授权全链代签`
  （capability_ref 见 `dispatch/M8/REPAIR-01/F05/order.json` 与
  `dispatch/M8/REPAIR-02/R01/order.json`）。
- 账本 append-only，seq325 不可改写；把文件改成 operator 会与事件不一致（`E_REGISTRY_MISMATCH`）。

## 处置

- 保留 seq325 的 agent 首签，不回写、不伪造 operator。
- `tests/test_artifact_review.py` 的两条 operator 签名断言对 **rev37** 显式放行
  `agent`，并引用本文件；既有 rev29/rev32/rev35/rev36 的历史豁免不变，
  **rev38 起仍须 operator 首签**。
- **rev38 起恢复常态：注册前必须 operator 首签**。若 M9 开工前仍未出现一次
  operator 首签、或 operator 未书面追认 rev37，M9 的 PRD 门禁不得放行。

## 授权来源

`operator@2026-11-23T01:45+08:00:M8 夜间授权全链代签`
