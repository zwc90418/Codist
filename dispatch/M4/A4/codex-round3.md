P0=0 P1=0 P2=0

1. **实现符合裁决条件。**  
   `_m4_placeholder_waiver` 读取并验证账本，账本异常或无 adoption 均返回 `False`（[`prd_revision.py:762`](F:/codist/src/codist/prd_revision.py:762)、`:764`、`:767`）；要求 `seq < adoption` 且存在事件 `prd_hash`（`:783`）；逐项校验 schema、kind/id/rev/hash（`:790`、`:796`）。调用仅位于缺少正式评审文件的分支（`:829`–`:832`）。`git diff --check -- src/codist/prd_revision.py` 退出码 0，diff 为 53 行新增、无删除。未发现“只看 seq/占位”、未比 hash 或 fail-open 漏洞。修法：无。

2. **四格测试完整且确实经过 `review_gate`。**  
   测试夹具先注册 rev19、再注册 ARCH（[`test_prd_review_waiver.py:42`](F:/codist/tests/test_prd_review_waiver.py:42)、`:43`）；`gate()` 直接调用 `prd_revision.review_gate`（`:48`–`:51`）。四用例分别覆盖放行、缺占位拒绝、hash 不符拒绝、post-adoption 拒绝（`:53`、`:57`、`:60`、`:64`），断言均为 `E_DECISION_MISSING` 码。收据 `08-waiver-test.txt:9`–`:12`：4 tests、OK、exit=0。修法：无。

3. **边界可核。**  
   真实账本 `ledger/current.jsonl:169` 是 PRD rev19，`:171` 是 `codist/arch@3` adoption；因此 `169 < 171`。rev20 测试在 ARCH 追加后才追加（测试文件 `:43`、`:65`），确实位于 adoption 之后，且仍断言拒绝。实现是严格比较 `seq >= adoption`，没有写成永久豁免。修法：无。

4. **三份收据与报告一致。**  
   `08` 为 4 例 OK；`09-rehearse-waiver.txt:2`–`:13` 显示副本账本 173→173、list/full 均 0；`10-rehearse-from-172.txt:4`–`:17` 显示 172→173、最后事件 seq173、ledger verify 0，`:19`–`:31` 显示 12 张旧图均 0。与 `report.md:107`、`:165`、`:181`–`:182` 及 `blocked.md:111`、`:129`–`:138` 一致。修法：无。

5. **没有越界。**  
   diff 只改 `src/codist/prd_revision.py`。PRD 注册门仍由 [`prd.py:216`](F:/codist/src/codist/prd.py:216) 的独立 `_review_gate` 处理，里程碑门仍由 `milestones.py:389` 处理；豁免只在首图 `prd_revision.review_gate` 的缺正式记录分支生效。修法：无。

6. **DRW-0014 无 P0/P1。**  
   两文件 SHA256 均为 `08BF7224BFE77AAFD5C9B8EE1A85394A3158F63D192FCE85C0FBDDC0D78C0F23`，哈希命令退出码 0。注册图 scope 中 AC 为 17 条（[`drawings/DRW-0014.md:1236`](F:/codist/drawings/DRW-0014.md:1236)–`:1253`），REQ 为 12 条（`:1255`–`:1267`），与候选文件相同；`codex.md:1` 明确为 P0=0、P1=0、P2=0。`09`、`10` 收据中的 `drawing check --stage list` 均 exit=0。当前环境直接重跑 `py -3 -B ...` 因无 Python 退出码 1，故以既有收据为执行证据。修法：无。

7. **账本口径诚实。**  
   当前真实账本读取为 173 行，尾事件为 `drawing.validated` seq173。报告和 blocked.md 都明确说明裁决书的 172 是历史基线，`logs/10` 是从 `git HEAD` 的 172 在临时副本重建 172→173 的演练，并未声称真实账本仍为 172；这种处理可接受。修法：无。

waiver-ok