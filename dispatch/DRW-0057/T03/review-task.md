# 独立评审任务：DRW-0057 / T03（REQ-197 / AC-223）

你是独立评审者。只读。**不要运行测试套件**（本仓全量套件要 30 分钟，会把你挂死）；要判断"某个命令是否真能过"，读测试代码和实现代码，不要执行。唯一允许执行的是 `py -X utf8 -c` 级别的极小读取脚本，或直接读文件。

## 1. 被评审对象

| 交付物 | 路径 |
|---|---|
| 实现（新建） | `src/codist/closure_debt.py`（332 行） |
| 测试（新建） | `tests/test_m10_debt.py`（239 行） |
| 说明文档 | `docs/M10A-debt-reconciliation.md`（51 行） |
| 被改的既有文件 | `src/codist/plan_inputs.py`（230 → 230 行，净 0） |
| 施工回执 | `dispatch/DRW-0057/T03/report.md` |

## 2. 合同：四条 case 的验收要求（原文取自图纸 T03）

- **c1 / C-10** `tests.test_m10_debt.DebtClearance.test_prd_check_green_at_close`：`closure_debt` 必须在**实际收口日**跑真实 `prd check` 得 exit 0，并分别核对 PRD 契约基线与 ARCH 三张例外表。缺处置时报红，符合处置后 exit 0。反例：`E_FIELD_MISSING`；缺一即拒。
- **c2 / C-11** `test_each_due_debt_disposed`：通用到期债**逐条**有可核处置——清偿证据、REQ-185 性质豁免、或 REQ-188 裁决；漏一项即拒；三种合规凭证可判；46 条历史占位只核原状和日期格式。
- **c3 / C-12** `test_batch_due_shift_rejected`：对照原快照拒绝**批量改 due**，即便改后的日期均未到。
- **c4 / C-13** `test_four_urgent_debts_require_separate_settlement`：`AC-40/43/46/47` 四笔单列，各自独立授权、理由与 M10 到期目标；少一项、只有顺延或普通裁决均拒。

## 3. 判定重点（按重要性排序）

1. **是否真在核事实，而不是核自己写的字段**。逐条问：这条断言在实现"根本没做那件检查"时会不会仍然通过？如果会，就是 P0/P1。
2. **反例是否真被拒绝**。每条 case 都要有"少一项/改一字节/换一份授权/批量顺延"被拒的断言，而不是只测 happy path。
3. **只读性**：`closure_debt` 是收口前置的只读工具。核对它有没有写账本、写文件、注册、重跑占位；测试是否证明了前后字节不变。
4. **原状锚定**：c3 要求"对照不可替换的 Git 对象 `9564fd399e6f770b59c4161051bd6eb611811ca0`"，而不是当日活表。读实现，确认它读的是 git 对象且对象缺失时会拒绝（fail-closed），不会拿活表顶替。
5. **哈希口径**：`debt_sha256` 是 UTC-8 JSON（键排序、`separators=(',',':')`、不转义 Unicode）。读实现核对，别信文档。
6. **有没有放宽既有断言 / 加 skip / expectedFailure**：搜 `skip`、`expectedFailure`、`xfail`。
7. **写集**：只允许上述 5 个文件（含测试与文档）。若发现动了别的文件，直接列出路径。
8. **`plan_inputs.py` 净变化 ≤ 0**：核对 230 行是否仍成立。

## 4. 已知的仓库级红项（**不要**算到 T03 头上）

以下是施工前就存在、已另行归因的红项，T03 已在回执里报备：

- `tests.test_plan_segments` 红：`src/codist/drawing_rituals.py:143` 的 `"current.jsonl"` 字面量（T01 遗留）。
- `tests.test_gate_decoupling` 红：`E_TEST_ISOLATION` 未登记进该测试的新码增量集合（T02 遗留）。

除此之外，如果 T03 让别的既有测试变红，那算 T03 的问题，要列出来。

## 5. 输出格式（必须逐节给）

```
VERDICT: pass | fail
COUNTS: P0=n P1=n P2=n P3=n

FINDINGS
- [P0|P1|P2|P3] 文件:行 — 问题一句话 — 为什么这是问题（引用合同条款或反例缺失） — 建议修法

CHECKED
- c1 …（一句话结论 + 你读了哪些行）
- c2 …
- c3 …
- c4 …

READONLY
- 是否有写账本/写文件/注册的路径：有/无，依据行号

SCOPE
- 实际改动文件清单 vs 允许清单：一致 / 越界（列路径）

COUNTS-TABLE
- closure_debt.py 行数 / test_m10_debt.py 行数 / plan_inputs.py 行数（你亲手数）
```

判定口径：**P0/P1 > 0 一律 fail**。P2 可 fail 也可 pass 但必须写明"收口前必须清"；P3 不影响 pass。不许给"基本通过""建议改进"这种模糊结论。

## 6. 已提供的施工方证据（要核，但不要照抄）

- 四条 case 单跑均退出 0；隔离收口执行器 `closure._run_command` 原样跑四条 `step.run` 也是 `actual_exit=0`、`isolation_violation=False`。
- 真实树预查：`py -X utf8 -B -m codist.closure_debt --root . --milestone M10A --now 2026-12-01` → 退出 2，`prd_check_exit=0`，历史占位 46，阻断对象为 AC-40/43/46/47 各自授权及另件清偿前件、以及非历史项 DRW-0048 rev1 / DRW-0049 rev20 缺处置。施工方明确声明这不是正式收口。

这些是施工方的自述，不是事实认定。你的结论只能来自代码与你亲手读到的文件。
