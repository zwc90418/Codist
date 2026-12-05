# DRW-0057 / T12 重跑（r2）：当前树有 3 条 AC case 红，先把它们修绿再收尾

**当前事实（我实测，2026-12-02T00:05）**：上一轮在收尾阶段撞网络断线（`read tcp 127.0.0.1:...: wsarecv forcibly closed`），代码改动已落盘但没跑完，结果是：

```
tests.test_m10_waiver …… Ran 9 tests — FAILED (failures=3)
FAIL: test_green_gate_still_required      # 期望 gaps 里有 E_RUN_DEBT_EXPIRED，实得 {'E_MILESTONE_NOT_READY'}
FAIL: test_report_has_three_columns       # counts.waived 0 != 1
FAIL: test_waiver_bound_to_finding_hash   # 期望 rc==2，实得 rc==0
```

行数：`tests/test_m10_waiver.py` **1453**（上限 1443），其余八个文件都在上限内（`waiver_manifest` 120/120、`waiver_receipt_model` 188/190、`evidence_waiver` 296/310、`closure` 1488/1554、`drawing` 1665/1710、`ledger_store` 425/425、`closure_debt` 430/430、`closure_model` 930/935）。

**本班要做的只有四件事**（不要重写设计，就在现有树上修）：

1. **把三条红修绿**，尤其注意方向：
   - `test_report_has_three_columns` 的 `waived` 计数为 0，说明**合法链路被你的新清单规则挡住了**——先查 identity/workspace 分类是否把合法夹具当成"身份文件被改"，再查收据是否根本没签发。
   - `test_waiver_bound_to_finding_hash` 期望"删改断言后旧授权失效、返回 2"，现在返回 0——说明基线比对没接上（或没触发）。
   - `test_green_gate_still_required` 期望缺口是 `E_RUN_DEBT_EXPIRED`，现在只剩 `E_MILESTONE_NOT_READY`——说明绿门/限期债的缺口没进 gaps。
   **不许**用放宽断言、删用例、`skip` 来换绿；也不许为了让合法链路通过而把"漂移必拒"的判据放松。
2. **把 `tests/test_m10_waiver.py` 收到 ≤ 1443 行**：只许压缩重复的夹具/辅助函数与注释，**断言一条不许删**。
3. **跑齐门禁**：C-44 `{python} -m unittest tests.test_m10_waiver -v`、C-45 `{python} -m unittest tests.test_m10_waiver.Waiver`、C-46 `{python} -m unittest tests.test_m10_waiver tests.test_m10_debt`、`drawing check --stage list`、`arch check`、`arch headroom`（九个文件都不得负剩余）。
4. **复审到 pass 才写 `STATUS: ready` 和 `dispatch/DRW-0057/T12/report.md`**：`py -X utf8 scripts/review.py --prompt-file <review-task.md> --out <out.md> --model gpt-6.2-astra --effort high`。复审要逐条回应 `dispatch/DRW-0057/T11/astra-final.md` 的 8 条 P1 + 1 条 P2（改在哪一行、哪条反例锁死）。网络已恢复；若再次断线，把"已跑到哪一步"写进 `dispatch/DRW-0057/T12/blocked.md` 再退出，不要留半截状态。

**边界不变**：写集就是 T12 的九个文件（`waiver_manifest.py`、`waiver_receipt_model.py`、`evidence_waiver.py`、`closure.py`、`drawing.py`、`ledger_store.py`、`closure_debt.py`、`closure_model.py`、`tests/test_m10_waiver.py`）；不许动账本/图纸/ARCH/reviews/docs；需要改 PRD 范围、AC 判据、ADR/层级或两键契约时只许 `propose(repair)` 上呈。
