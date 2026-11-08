# 你这一轮的活：DRW-0016 / T04

你是**施工 worker**，不是督导。工作区 `F:\codist`（Windows，Python 3.12，只用标准库）。

## 先读（只读，不要改）

1. `F:\codist\drawings\DRW-0016.md` —— 找 **T04「AC 可解析门与入口生产者」**，它的 `scope` / `created` / `touches` / `steps` / `done_when` / `traces` 是合同。
2. `F:\codist\prd\PRD-0001.md` 的 **REQ-112 / REQ-113** 与 **AC-136 / AC-137**（PRD rev28）。
3. `F:\codist\tests\test_audit_fixes.py` 的 `AcResolvability`（c1…c2）与 `EntryProducer`（c1…c4）——现在是 `_pending(...)`，本轮换成真断言并变绿。
4. `F:\codist\dispatch\AUDIT-2026-11-08\MERGED.md` 的 **B1**（`drawing.py:749-752`：`root/src` 不存在就整段跳过 AC 可解析门 → 缺源码树等于通过）与 **B2**（入口 `invoke` 没有生产者，`is_new` 的新建文件绕过属主判定）。
5. `F:\codist\src\codist\drawing.py`、`drawing_selfproof.py`、`drawing_checks.py`、`ownership.py`、`declarations.py`、`entry_authority.py`。

## 要实现什么

**AC 可解析门 fail-closed（REQ-112）**
- 缺源码树**不等于**通过：按图纸声明的 `modules` 与 `path_prefix` 判可解析性，判不了就拒。
- **两个方向都要有证据**：c1 声明足以判定时可解析 → 放行；c2 判不了 → 拒（`--root` 指向没有 `src/` 的夹具）。
- REQ-64 的严格门不得因为目录不存在而整段关闭；把那段「目录不在就 return」的短路删掉或改成 fail-closed。

**入口必须有生产者（REQ-113）**
- 入口 `invoke` 的 `-m` 模块必须**同时**：本图 `modules` 声明、且被某个任务的 `created` 或 `authority` 覆盖。
- 两个反向各一个 case：c2 **有覆盖但没声明** → 拒；c3 **声明了但没有覆盖** → 拒。
- c4：`is_new` 的新建文件仍要走属主判定，不得因为「新建」就免检。

## 硬规矩

- **不许改**：`prd/`、`arch/`、`docs/`、`drawings/`、真实 `ledger/`、`reviews/`、`dispatch/AUDIT-2026-11-08/`、`dispatch/DRW-0016/T01|T02|T03/`。
- 只能写：`src/codist/`、`tests/`、`dispatch/DRW-0016/T04/`。夹具放 `tests/fixtures/audit/` 你专用的子目录（**不要**复用 T01 的 `cases-*` 夹具目录）。
- 不要 `git commit` / `git add`；不要自己判自己通过。
- 卡住写 `dispatch/DRW-0016/T04/proposal.md`：一行 `propose(repair | fix-only | continue)` + 理由 + 需要的决定，然后停。

## 退出条件（实际跑，输出贴进 result.md）

```
$env:PYTHONPATH='F:\codist\src'
py -3 -m unittest tests.test_audit_fixes.AcResolvability tests.test_audit_fixes.EntryProducer -v
py -3 -m unittest tests.test_drawing_contract tests.test_strict_gate tests.test_ownership tests.test_entrypoint_reference
py -3 -m codist.drawing check drawings/DRW-0016.md --stage list
py -3 -m codist.prd check prd/PRD-0001.md
```

前两组必须绿；后两条必须 exit 0（PRD 侧只允许既有 `E_AC_UNREACHABLE` warn）。**不许**为了让测试变绿去改图纸或 PRD。

结果写进 `F:\codist\dispatch\DRW-0016\T04\result.md`，最后 ≤15 行回复我。
