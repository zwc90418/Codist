# C9-A 第 2 轮：按 astra r1 的 P1 收紧 c3 断言

只改 `tests/test_audit_fixes.py` 的 `UpstreamPin.test_c3_historical_drawing_pin`，别的一律不动。

## 评审意见（P1，必须先修）

当前写法 `self.assertGreaterEqual(current_pin["rev"], pinned_rev)` 加 PRD 哈希比对，**允许整张图回退到已注册的 rev2**：rev2 钉 PRD rev22，`22 >= 22` 且哈希相符，`--stage list` 也接受哈希相符的历史 revision。断言因此检不出「图纸被回退」。

## 要求

从账本取 `DRW-0015` **最新**的 `drawing.validated` 事件（`payload.drawing_id == "DRW-0015"`，按事件序取最后一条），把它声明的 `revision` 与 `payload.prd`（id/rev/hash）与当前图纸块逐项比对：

- 当前块 `revision` 必须等于账本里最新注册的 revision（回退即失败）；
- 当前块 `prd` 的 id/rev/hash 必须等于该事件的 `payload.prd`；
- 其余原有断言保留：历史样本取 rev2、`pinned_rev < latest`、账本与 `prd/PRD-0001.rev22.json` 两侧 hash 相等、`prd_hash(machine)` 相等、CLI 退 0。

先跑通 `python -m unittest tests.test_audit_fixes.UpstreamPin`，把前后证据存到 `dispatch/C9-A/run/14-c3-r2-*.out`，再写 `dispatch/C9-A/review-task-r2.md` 请评审复审（同一条 `codex exec -m gpt-6.2-astra …` 命令，输出 `dispatch/C9-A/codex-r2.md`）。评审 P0/P1 清零后写 `report.md`（含两轮改动与证据），末尾 `STATUS: done`。
