P0=0 P1=0 P2=0

1. `_m4_placeholder_waiver`（`src/codist/prd_revision.py:754-800`）严格要求 `seq < adoption_seq`，并绑定 `prd.registered.payload.prd_hash`；调用仅在正式评审文件缺失的分支（829-832）。rev20 测试仍返回 `E_DECISION_MISSING`（`tests/test_prd_review_waiver.py:64-68`）。

2. 账本异常、无 adoption、注册事件缺失、占位缺失或 schema/kind/id/rev/hash 任一不符均返回 `False`（764-800），随后统一追加 `E_DECISION_MISSING`（833-837），fail-closed。

3. 豁免只接入 `review_gate` 的缺正式评审分支。PRD 注册门（`src/codist/prd.py:216-238`）、里程碑占位门（`src/codist/milestones.py:389-404`）、图纸占位门（`src/codist/drawing_arch_pin.py:537-543`）仍独立判定。

4. 候选与已注册图纸 `Get-FileHash` 均为 `08BF7224…`，字节相同；机器块集合包含完整 17 条 AC（AC-91、AC-110…125）和 12 条 REQ（REQ-72、REQ-91…101）。`drawing_hash` 为 `16f0e1f9…`（候选第 1110 行）。`logs/09-rehearse-waiver.txt:5-29` 与 `logs/10-rehearse-from-172.txt:6-32` 均显示 `--stage list/full` 退出 0，旧图 12 张全为 0。

5. `logs/08-waiver-test.txt:8-12` 为 4 tests OK、exit=0。`logs/09` 明确 173→173、exit=0；`logs/10:4-17,33` 明确副本 172→173、seq=173、`ledger verify --full`=0。`report.md:181-182,254-255` 和 `DONE.md:24-27` 如实区分真实账本已为 173 与 172 基线重建副本。

6. 未发现真实 P0/P1/P2 缺陷。

final-ok