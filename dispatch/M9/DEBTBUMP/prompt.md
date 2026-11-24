# M9-DEBTBUMP：把两条评审债测试的期望一次性改到实测值（30→32、4 条未清→6 条）

你是本仓施工 worker。这一轮**只改 2 个测试文件的两个断言**，不跑全量套件，不 Git，不碰别的任何文件。

## 事实（督导已实测，可复核）

`M9 立项期新增了两条占位评审债`：`PRD-0001 rev39`、`ARCH-0001 rev33`（`due=2026-12-31`）。
`reviews/REVIEW-DEBT.json` 现在 **32 条**，未清 **6 条**。

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"
py -X utf8 -c "from pathlib import Path;from codist import review_debt;print([(r['artifact']['id'],r['artifact']['rev'],r['status']) for r in review_debt.outstanding(Path('.'))])"
# 实测输出： [('DRW-0023', 9, 'placeholder'), ('DRW-0024', 1, 'placeholder'), ('PRD-0001', 38, 'placeholder'), ('ARCH-0001', 32, 'placeholder'), ('PRD-0001', 39, 'placeholder'), ('ARCH-0001', 33, 'placeholder')]
```

## 要做的事

1. `tests/test_review_debt.py`：`test_real_debt_enumerates_every_drawing`
   - `self.assertEqual(len(rows), 30)` → `32`；
   - `outstanding()` 的期望元组列表**追加两项**（保持实测顺序，追加在末尾）：
     `("PRD-0001", 39, "placeholder")`、`("ARCH-0001", 33, "placeholder")`；
   - 注释补一句：`rev39 PRD 与 rev33 ARCH 各一条占位债（M9 立项：REQ-172…181 / supervisor 组件与 12 个 planned 模块）`。
2. `tests/test_review_debt_retro.py`：`test_historical_records_are_consumed_under_the_reviewed_semantics`
   - `[row["artifact"]["id"] for row in review_debt.outstanding(ROOT)]` 的期望改成实测 6 项：
     `["DRW-0023", "DRW-0024", "PRD-0001", "ARCH-0001", "PRD-0001", "ARCH-0001"]`；
   - 注释补一句：`重复的 PRD-0001/ARCH-0001 是不同 revision（rev38/rev32 与 rev39/rev33），不是笔误。`

## 不许

- 不许把断言改成 `assertGreaterEqual` / 排序后比较 / 从文件动态推导期望值（那是把护栏拆掉）。
- 不许改 `reviews/`、`ledger/`、`src/`、`prd/`、`arch/`、`docs/`、`reqdiscuss/`。
- 不许跑全量套件（督导跑），不许 `codex exec`（收束期纪律，最后统一 astra 复核）。

## 验收（你跑，贴真实输出）

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m unittest tests.test_review_debt -v
py -X utf8 -m unittest tests.test_review_debt_retro -v
py -X utf8 -m codist.review_debt check
```

三条都绿（后者 exit 0、`32 条，未清 6 条`）才写 `report.md`（首行 `STATUS: done`）。
`gates.log` 只许命令追加；`git status --porcelain` 里应只有这 2 个测试文件 + 你的 dispatch 产物。

## 产物

`dispatch/M9/DEBTBUMP/{receipt.md, report.md, gates.log}`（`prompt.md` 只读）。
