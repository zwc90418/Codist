# M9-RENUM：把 PRD 的 revision 从 42 改成 40（保持单调：已注册最大是 39）

只改 `prd/PRD-0001.md` 的两处：`"revision": 42 → 40`，以及版本记录区那三行 rev40/41/42 合并成一行。不 Git、不碰别的目录。

## 为什么

- 账本里 PRD 已注册的最大 revision 是 **39**（seq 418）；rev40/41/42 都只是**工作稿**，从未注册。
- `codist.prd check prd/PRD-0001.md` 现在报 block `E_REVISION_NOT_MONOTONIC`（文件写 42，注册面是 39）。
- 按"已注册 + 1"的规矩，这份定稿应注册为 **rev40**。

## 要做的事

1. 机器块 `"revision": 42` → `"revision": 40`（**只改这一处数字**，其它字段一个不许动）。
2. 版本记录区里，把我先前写的这三行

   ```
   > 版本记录：**rev40**（…）
   > 版本记录：**rev41**（…）
   > 版本记录：**rev42**（…）
   ```

   合并成**一行**（删掉另两行）：

   ```
   > 版本记录：**rev40**（2026-11-25）M9 立项定稿：新增 REQ-172…REQ-181 与 AC-198…AC-207（10 条督导运行时能力与 46 条验收 case）。此前工作稿 rev39/40/41/42 经四轮独立评审（`codex gpt-6.2-astra` 只读，`dispatch/M9/REVIEW-PRD39/`）逐轮收敛：r1 fail(P0=5/P1=16/P2=1) → r2 fail(P0=2/P1=4/P2=1) → r3 fail(P0=0/P1=1/P2=1) → r4 **pass(P0=P1=P2=0)**；本版即 r4 通过的那份内容，编号按"已注册最大 rev39 + 1"落为 rev40。M1–M8 已收口条款零改动。
   ```

3. 原三行里如果有对具体修法的描述（如"REQ-172 改新事件 dispatch.reconciled"），**不要丢**——把关键修法浓缩成一句放进上面那行末尾或紧随的一段普通正文里（放在机器块之前的散文区即可，别进 JSON）。

## 验收（贴真实输出）

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 dispatch/M9/verify_prd.py prd/PRD-0001.rev39.json
py -X utf8 -m codist.prd check prd/PRD-0001.md
```

期望：`rev=40 reqs=181 acs=207 max_stmt<=300`、`criterion/cases bijective: True`、changed 仍是那 10+10；
`prd check` 里**不再有** `E_REVISION_NOT_MONOTONIC`，只剩 `E_CONFIRMATION_STALE`（我随后签）与
`E_PRD_BASELINE_PIN`（我随后重冻）这两条督导门，以及既有的 109 条 `E_PRD_CONTRACT_DEBT` warn。

产物：`dispatch/M9/RENUM/{receipt.md, report.md, gates.log}`。
