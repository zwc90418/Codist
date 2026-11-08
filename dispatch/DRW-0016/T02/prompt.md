# 你这一轮的活：DRW-0016 / T02

你是**施工 worker**，不是督导。工作区 `F:\codist`（Windows，Python 3.12，只用标准库）。

## 先读（只读，不要改）

1. `F:\codist\drawings\DRW-0016.md` —— 已注册图纸。找 **T02「评审记录与签名身份」**：它的 `scope` / `created` / `touches` / `steps` / `done_when` / `traces` 就是你这轮的合同。
2. `F:\codist\prd\PRD-0001.md` 的 **REQ-108 / REQ-109** 与 **AC-132 / AC-133**（PRD rev28）。
3. `F:\codist\tests\test_audit_fixes.py` 里的 `ReviewRecord`（c1…c4）与 `SignIdentity`（c1…c5）两组方法——它们现在是 `_pending(...)`，你的活是换成真断言并变绿。
4. `F:\codist\dispatch\AUDIT-2026-11-08\MERGED.md` 的 A1（评审记录是四字段 stub 也能放行）与 A2（账本记了假的 `confirmed_by: "operator"`）——这两条是这轮要修的真问题。
5. `F:\codist\src\codist\review_placeholder.py`、`prd.py`、`prd_registration.py`、`ledger_core.py` 的现有实现。

## 要实现什么

**评审记录必须可核（REQ-108）**
- 只有同时含 `conclusion`（`pass` / `pass-with-notes` / `fail`）、`reviewer`（身份+独立性声明）、`at`（带时区）、`scope`（被评对象的 REQ/AC 范围摘要）四项的记录，才算「可用于放行」；缺项或结论不是 pass 系 → 只能登记为债务，**不得放行**。
- `at` 不带时区 = 判不了 → 拒。
- 今天那个「只写 conclusion 的一行 stub 也能过 `--stage list` 与 `full`」的口子必须堵死：**证明它红**（在测试里构造 stub 并断言被拒）。

**签名身份必须绑定（REQ-109）**
- `confirmed_by` 记**实际签署者**（默认 `agent`），`validator` 记执行写入的工具模块（仍是 `codist.<module>`）；两者是同一事实里两个不同字段，混用或缺失即拒。
- 没有显式授权时，任何路径都不得写出 `confirmed_by: "operator"`（A2 那条假 operator 就是这轮要修的）。
- 操作员显式授权代签时：`confirmed_by` 记实际签署者，**另记授权来源**，两个事实都能从账本读出；无授权代签 → 拒 + 留痕。
- 只读校验者：不改任何文件即可复算摘要、核对签名与内容一致。

## 硬规矩

- **不许改**：`prd/`、`arch/`、`docs/`、`drawings/`、`ledger/`（真实账本）、`reviews/`、`dispatch/AUDIT-2026-11-08/`、`dispatch/DRW-0016/T01/`。
- 你只能写：`src/codist/`、`tests/`，以及 `dispatch/DRW-0016/T02/`。测试夹具放 `tests/fixtures/audit/` 下你自己的子目录，别动别人的。
- 不要 `git commit`、不要 `git add`；不要自己判自己通过。
- 卡住就写 `dispatch/DRW-0016/T02/proposal.md`：一行 `propose(repair | fix-only | continue)` + 理由 + 需要的决定，然后停。

## 退出条件（必须实际跑，输出贴进 result.md）

```
$env:PYTHONPATH='F:\codist\src'
py -3 -m unittest tests.test_audit_fixes.ReviewRecord tests.test_audit_fixes.SignIdentity -v
py -3 -m unittest tests.test_prd_checks tests.test_prd_consistency tests.test_prd_cases_contract
py -3 -m codist.prd check prd/PRD-0001.md
py -3 -m codist.drawing check drawings/DRW-0016.md --stage list
```

前两组必须绿；后两条必须 exit 0（PRD 侧只允许既有 `E_AC_UNREACHABLE` warn）。**不许**为了让测试变绿去动 PRD 或图纸。

把「改了哪些文件、每处为什么、四条命令的真实输出、还有什么没做」写进
`F:\codist\dispatch\DRW-0016\T02\result.md`，最后用不超过 15 行回复我。
