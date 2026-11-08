# 你这一轮的活：DRW-0016 / T03

你是**施工 worker**，不是督导。工作区 `F:\codist`（Windows，Python 3.12，只用标准库）。

## 先读（只读，不要改）

1. `F:\codist\drawings\DRW-0016.md` —— 找 **T03「豁免/授权入账与重签」**，它的 `scope` / `created` / `touches` / `steps` / `done_when` / `traces` 是合同。
2. `F:\codist\prd\PRD-0001.md` 的 **REQ-110 / REQ-111** 与 **AC-134 / AC-135**（PRD rev28）。
3. `F:\codist\tests\test_audit_fixes.py` 的 `WaiverGrant`（c1…c3）与 `Resign`（c1…c4）——现在都是 `_pending(...)`，本轮换成真断言并变绿。
4. `F:\codist\dispatch\AUDIT-2026-11-08\MERGED.md` 的 **A4**（waiver/grant 没进账本，账本分不出「评审过」与「豁免放行」）与 **B3**（`prd confirm` 只签一次，升版后重签必须人手删机器块）。
5. `F:\codist\src\codist\ledger_core.py`、`ledger_shapes.py`、`prd.py`（`confirm` / `--resign` 路径）、`closure.py`。

## 要实现什么

**豁免与授权入账（REQ-110）**
- 占位（waiver）与授权（grant）各写一条可核事件，含：对象（AC/图纸/任务 id）、版本、理由、到期、授权来源。
- 账本 fold 后必须能区分三种状态：**评审过** / **豁免放行** / **没有记录**；「豁免放行」不得被当成「评审过」。
- 缺理由、缺到期、缺来源的事件必须拒写（fail-closed），并在测试里各构造一个反例。

**升版后的重签（REQ-111）**
- `prd confirm --resign`：重算摘要 → 写新签名 → **保留旧签名历史** → 同内容重复执行为幂等（文件字节不变、不新增事件）。
- 整个重签过程**不需要人手改机器块**（今天那个「先删掉 confirmation 段再 confirm」的手工步骤必须消失）。
- 旧签名历史要能从账本读出（至少读出 `digest` 与 `at` 的前后两条）。

## 硬规矩

- **不许改**：`prd/`、`arch/`、`docs/`、`drawings/`、真实 `ledger/`、`reviews/`、`dispatch/AUDIT-2026-11-08/`、`dispatch/DRW-0016/T01|T02/`。
- 只能写：`src/codist/`、`tests/`、`dispatch/DRW-0016/T03/`。夹具放 `tests/fixtures/audit/` 你专用的子目录。
- 不要 `git commit` / `git add`；不要自己判自己通过。
- 卡住写 `dispatch/DRW-0016/T03/proposal.md`：一行 `propose(repair | fix-only | continue)` + 理由 + 需要的决定，然后停。

## 退出条件（实际跑，输出贴进 result.md）

```
$env:PYTHONPATH='F:\codist\src'
py -3 -m unittest tests.test_audit_fixes.WaiverGrant tests.test_audit_fixes.Resign -v
py -3 -m unittest tests.test_ledger_core tests.test_prd_revision tests.test_prd_consistency
py -3 -m codist.ledger verify --full
py -3 -m codist.prd check prd/PRD-0001.md
```

前两组必须绿；`ledger verify --full` 与 `prd check` 必须 exit 0。**不许**为了让测试变绿去改 PRD、图纸或真实账本。

结果写进 `F:\codist\dispatch\DRW-0016\T03\result.md`，最后 ≤15 行回复我。
