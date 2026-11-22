# 历史首签例外：PRD-0001 rev35 / rev36

仅这两版：账本 `prd.registered` seq298（rev35，2026-11-22T09:10:00+08:00）和 seq303（rev36，2026-11-22T09:55:00+08:00）记录 `confirmed_by=agent`。账本保持 append-only，不补写或冒记 operator 首签。

授权来源：`dispatch/M7B/OPS-LOG.md`「操作员授权」记录的 2026-11-21 原文：“无人化值守期间，非取舍型/需求/大架构决策由 agent 做最优决策；只有必须操作员拍板的决策才停。”同节记录了 T0 注册。GREEN1 的操作员指令要求按 rev29/rev32 先例登记这两版的历史例外。

处置：`tests/test_artifact_review.py` 只对这两版核对已记录的 agent 首签及带时区时间戳，不改历史，不扩大到新版本。下一次升版仍必须在注册前由 operator 首签。
