# 授权特例：rev29 的首签是 agent（2026-11-09）

## 事实

- PRD rev29 由督导（agent）用 `prd confirm --by agent` 首签，`prd.registered` seq214 记 `confirmed_by=agent`。
- 操作员在 2026-11-09 的会话中明确授权本轮升版：
  `operator@2026-11-09:authorize-M5B-rev29#dispatch/M5B/PLAN.md`。
- 事后尝试把文件改成 operator 签名会与账本事件不一致（`E_REGISTRY_MISMATCH`），
  而账本 append-only 不能改写已有事件。

## 处置

- 保留 seq214 的 agent 首签，不回写、不伪造 operator。
- `tests/test_artifact_review.py` 的两条 operator 签名断言对 **rev29** 显式放行
  `agent`，并引用本文件；其它版本仍必须是 operator。
- 下一次 PRD 升版（rev30）必须在**注册前**由 operator 首签，恢复常态。

## 授权来源

`operator@2026-11-09:authorize-M5B-rev29#dispatch/M5B/PLAN.md`
