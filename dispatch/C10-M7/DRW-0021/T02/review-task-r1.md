# 独立复审：DRW-0021/T02 提交合同与提交门

只读复审。不要跑测试套件、不要写 Git、不要改文件。按 P0/P1/P2 列问题；没有阻塞就写 `REVIEW: pass`，有 P0/P1 写 `REVIEW: block`。

## 审查对象

- 图纸：`drawings/DRW-0021.md` §5「阶段与提交（T02）」、§6、§7
- 需求：`prd/PRD-0001.md` REQ-142、REQ-143、REQ-149、REQ-151；AC-167（c1–c7）、AC-168（c1–c11）
- 实现：`src/codist/submit.py`（新，381 行）
- 测试：`tests/test_worker_contract.py` 的 `Lifecycle` / `Submit` 类；夹具 `tests/fixtures/worker/submit/`
- 接缝修复：`src/codist/worker_config.py` 的 `skill_drift` 改为显式接收 events；`src/codist/doctor.py` 传入 `worker_runtime.worker_events`
- 收据与日志：`dispatch/DRW-0021/T02/receipt.md`、`dispatch/DRW-0021/T02/run/`

## 重点核查

1. **提交门只关制品类**：代码 worker 是否完全绕过 `submit_gate`，`accept_code` 是否只在 `type=code` 报告与内容哈希绑定后才给 `accepted`。
2. **不另造 P0–P3 表**：findings / argue / P2 是否真的消费 `review_checks.gates` 的结论，还是在自己重算一套。
3. **stale 只看内容哈希**：签署是否只改 `confirmation` 而不触发 stale；报告与 artifact 字节的绑定是否可独立复核。
4. **P2 接收**：收据说「督导在 `reviews/P2-DEBT.json` 落账，并用账本 `note.closed` 关联 worker 的 `note.recorded` 移交」。请核查这是否满足 REQ-143「P2 列出完整申请并由督导接收落账（owner/到期归督导）」，特别是：
   - worker 是否能自己写 `note.closed` 或自己把 P2 写进债表；
   - 债表里的 owner/due 是否必须与 worker 申请逐项一致；
   - 督导接收事件是否真的不可由 worker 伪造；
   - 有没有「申请齐全但督导未接收也放行」的旁路。
5. **review type 匹配**：requirements→prd、arch→arch、management→milestones|drawing、code→code 是否在提交门与代码验收两处一致。
6. **阶段序列**：requirements discussion→prd 的越级拒绝、management 的 milestones/drawing 并列、arch 单阶段，是否有测试真正覆盖，而不是只测一个类型。
7. **收据绑定**：缺收据、`config_digest` 不一致是否走 `worker_receipt` 的既有判定，而不是重复实现。
8. **接缝修复**：`worker_config` 不再 import `worker_runtime`；doctor 仍能在 monkeypatch `worker_runtime.worker_events` 后报 `worker_runtime.worker_events` 漂移。check `arch check` 的 `E_ARCH_LAYER_IMPORT` 是否消失（不要跑 `arch check`，读代码判断）。

## 证据

- 21 项 Lifecycle/Submit 通过；239 项指定回归通过；两组 red 均为真实 `AssertionError`。
- 收据含 7+11 条 AC 对照、stale 哈希前后值、P2 债表前后摘要与 `note` 事件 seq。

## 输出

按 P0/P1/P2 写具体文件行号与判据；最后一行 `REVIEW: pass` 或 `REVIEW: block`。
