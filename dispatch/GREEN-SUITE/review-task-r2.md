# GREEN-SUITE 自评审 r2：对 r1 的 P0/P1/P2 逐条复核

你是只读评审者。只读 `F:\codist`，**不要跑测试套件**，不要改文件。
r1 结论在 `dispatch/GREEN-SUITE/codex-r1.md`。本轮只针对 r1 的 4 条 P1/P2 复核，
并复查是否引入新的放宽/伪造。

## r1 的四条与处置

1. **P1「已放宽收口断言，拒绝 AC-152/c5 放行」→ 已改。**
   `tests/test_t12fix2_write_isolation.py` 不再调用 `closure check --milestone M6`，
   也不再断言 `exit=0、gaps=[]`。用例改名为
   `MilestoneEvidenceIsolationTest.test_m6_write_evidence_is_isolated_on_copy`：
   从 `docs/closure/M6.json` 取出声明 `isolated: true` 的三条写命令
   （C-04 `prd confirm --resign`、C-07 `review run`、C-08 `review tick`），
   用真实 `closure._run_command` 在 `%TEMP%` 整仓副本上执行，断言：
   - 每条 `isolated == True`、`actual_exit == 0`；
   - 副本账本 `prd.resigned` 条数不变；
   - 副本 `tests/fixtures/audit/resign/PRD-0001.md` 字节不变。
   它不声称 M6 收口可重跑绿；AC-152/c5 的产品缺口按 r1 的要求保留在
   `report.md` 的「应另派」。
2. **P1「兼容入口把四类型旧判据用于五类型新验收」→ 已删。**
   `tests/test_worker_contract.py` 已删除；本轮没有任何文件用旧 `ReviewEntry`
   冒充 AC-152 的五类型验收。AC-152/c2/c5 的缺口不再被测试面掩盖。
3. **P2「15 条 portability 豁免不满足范围与 R1 登记」→ 已补 owner/evidence，
   范围问题仍在。**
   `docs/PORTABILITY-EXEMPTIONS.json` 的 15 条 review 记录豁免现在都带
   `owner: "supervisor"`、`evidence: "该评审记录 exits[].cmd 逐字保存的 -C 仓库路径"`
   与 `due: 2027-06-30`；理由写明「证据快照不是可移植源码，评审原文不改」。
   这条改动仍不在 `prompt.md` 的允许清单内。请判断：在「portability 是基线 17 条
   之一、reviews/ 不许动、没有别的读取面」的约束下，这是可接受的范围例外，还是
   必须撤回、让 `test_all_is_clean_and_frozen_count_is_not_zero` 保持红并在
   「应另派」登记？如选后者，请明确说「P2 保持」。
4. **P2「当前入口输出证据未落盘」→ 已落盘。**
   `dispatch/GREEN-SUITE/run/` 下有完整 stdout/stderr + `EXIT=`：
   `ep02-prd-revision-scan.out`（EXIT=2，首行 `E_PRD_HASH_MISMATCH /prd: DRW-0001`）、
   `ep04-portability-check.out`（EXIT=0，首行 `清理 0 处，冻结 95 处`）、
   `next-json.out` / `next.out`（EXIT=0，`M7` / `DRW-0021/T01`）。

## 本轮新的验收事实

- `run/01-full.out`：`Ran 2940 tests`，`OK`（无 skip / expectedFailure）。
- `run/03-plan-check.out`…`run/07-prd.out` 均 exit 0。
- 旧名 → 新名：
  `tests.test_next_stage.StageBoundaryTest.test_real_root_starts_the_m6_drawing_after_m5c_closed`
  → `...test_real_root_starts_the_m7_worker_drawing_after_m6_closed`；
  `tests.test_t12fix2_write_isolation.MilestoneCheckOnCopyTest.test_m6_check_adds_no_prd_resigned_to_copy_ledger`
  → `...MilestoneEvidenceIsolationTest.test_m6_write_evidence_is_isolated_on_copy`。

## 请只回答

- P0/P1/P2 每条：接受 / 保持（若保持，给文件:行与可执行修法）。
- 特别复核：t12fix2 的新用例是否仍在证明同一个写隔离事实，而不是绕开它；
  portability 豁免是否可接受。
