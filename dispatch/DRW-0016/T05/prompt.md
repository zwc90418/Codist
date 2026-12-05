# 你这一轮的活：DRW-0016 / T05

你是**施工 worker**，不是督导。工作区 `F:\codist`（Windows，Python 3.12，只用标准库）。

## 先读（只读，不要改）

1. `F:\codist\drawings\DRW-0016.md` —— 找 **T05「上游 pin 与里程碑确认」**，它的 `scope` / `created` / `touches` / `steps` / `done_when` / `traces` 是合同。
2. `F:\codist\prd\PRD-0001.md` 的 **REQ-114** 与 **AC-138**（PRD rev28）。
3. `F:\codist\tests\test_audit_fixes.py` 的 `UpstreamPin`（c1…c6）——现在是 `_pending(...)`，本轮换成真断言并变绿。
4. `F:\codist\dispatch\AUDIT-2026-11-08\MERGED.md` 的 **B4**（锚点单调基线没接上：删锚点/降级不会拒）与 **B5**（`milestones confirm` 读的是未注册的 PRD 工作稿）。
5. `F:\codist\src\codist\milestones.py`、`prd_registration.py`、`prd_used.py`（若存在）、`anchor_claims.py`、`claims.py`、`canonical.py`。

## 要实现什么

**下游只认「它自己引用的那一版注册登记」（REQ-114）**
- c1：下游引用的版本与账本已注册版本一致 → 放行。
- c2：Markdown 工作稿与已注册版本不一致 → 拒（**今天 `milestones confirm` 读的是工作稿，这条要真的拒**）。
- c3：按 REQ-37，历史图纸钉住的旧版本仍可取 hash、仍可校验，不因 PRD 升版失效。
- c5：里程碑确认必须**从账本读 pin**；计划工作稿里的 pin 与账本不一致 → 拒。
- c6：PRD、ARCH、计划三方 pin 各自都有登记但互不一致 → 拒（不是取其中之一了事）。

**PRD 新版本注册核锚点单调基线（REQ-114 后半句 / B4）**
- c4：历史锚点不得消失；判定不得降级（`prd` → `to_prd`/`out_of_scope` 之类降级要拒）；判不了就拒。

## 硬规矩

- **不许改**：`prd/`、`arch/`、`docs/`（除 `docs/plan.milestones.json` 的读取逻辑由代码改，不是你手改）、`drawings/`、真实 `ledger/`、`reviews/`、`dispatch/AUDIT-2026-11-08/`、`dispatch/DRW-0016/T01|T02|T03|T04/`。
- 只能写：`src/codist/`、`tests/`、`dispatch/DRW-0016/T05/`。
- 不要 `git commit` / `git add`；不要自己判自己通过。
- 卡住写 `dispatch/DRW-0016/T05/proposal.md`：一行 `propose(repair | fix-only | continue)` + 理由 + 需要的决定，然后停。

## 退出条件（实际跑，输出贴进 result.md）

```
$env:PYTHONPATH='F:\codist\src'
py -3 -m unittest tests.test_audit_fixes.UpstreamPin -v
py -3 -m unittest tests.test_milestones_confirm tests.test_anchor_baseline tests.test_prd_registration
py -3 -m codist.milestones check --root .
py -3 -m codist.prd check prd/PRD-0001.md
```

前两组必须绿；后两条必须 exit 0。**不许**为了让测试变绿去改 PRD / 图纸 / 真实账本 / 真实 plan。

结果写进 `F:\codist\dispatch\DRW-0016\T05\result.md`，最后 ≤15 行回复我。
