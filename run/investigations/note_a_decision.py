import io
from datetime import datetime, timezone, timedelta

stamp = datetime.now(tz=timezone(timedelta(hours=8))).strftime('%H:%M')
block = f"""

## 10.2 {stamp} 裁定 A 落地：修复轮改走增量评审

操作员 2026-11-27 12:19 裁定 **A**：同图纸同任务的修复轮按上一轮报告做 delta，不再全量重审。

- **契约现状**：REQ-142 原文把 delta 限定为「同派发同任务」（`首轮 rev=1/baseline，后续 rev=k/delta；materials 绑同派发同任务上份 prior_report`），因此每个修复轮都是新派发 → 第 1 轮 → baseline。账本实证：代码评审 27 条全部 `mode=baseline / round=1`，delta 记录 0 条；文档类 delta 46 条（按版本链接）。
- **代码改动（督导侧，最小面）**：
  1. `src/codist/review.py`：给了 `--prior-review` 且指向 `reviews/` 下的正式记录时，轮次取「前报轮次 + 1」，不再被 `round_context=1` 挡死。
  2. `src/codist/review_lenses.py`：`prior_path` 接受 `reviews/<任意合法名>.json`（原先只认 `RV-` 前缀）；`_prior_findings` 由「同派发上一轮」放宽为「同任务更早的一轮」，其余校验（同任务/同受审束/字节 sha 绑定）不变。
  3. `tests/test_review_lenses.py`：新增 2 条用例（跨派工前报路径可接受、跨派工旧未结项可读；同轮次与异任务仍拒）。评审相关 45 条测试全绿；`review.py` 2101/2102 行、`review_lenses.py` 400/400 行均未超。
- **待办（契约纸面）**：PRD 升版改 REQ-142，把「修复轮沿用同任务上一轮报告」写进契约，并过覆盖门与评审；排在 T01 收口后立即做。历史 27 条 baseline 记录不改写（它们合规于旧口径）。
- R29 已派（引导书 sha `31996306…`，激活 seq 692，派工 `D-3c33dccd…`）：先恢复绿（ledger_view 403→≤400、补 `dispatch.started` 前置），再收尾 R27 的两条 P2，评审必须带 `--prior-review` 走 delta。
"""
with io.open('dispatch/M9/SUPERVISOR-STATE.md', 'a', encoding='utf-8', newline='\n') as fh:
    fh.write(block)
print('appended', len(block))
