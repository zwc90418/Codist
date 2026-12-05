<!-- preflight: task=M9-DEBT-PIN-2 drawing=- stage=build write=tests/support.py -->

# 小修：把评审债常量从 36/10 更新到 37/11

督导刚注册 **ARCH rev37**（`supervisor_reconcile` 转正，`arch.registered` seq 434），
`reviews/REVIEW-DEBT.json` 现在 **37 条、未清 11 条**（新增 `ARCH-0001 rev37` 占位债）。
两个常量在 `tests/support.py`：`EXPECTED_DEBT_TOTAL`（当前 36）、`EXPECTED_DEBT_OUTSTANDING`（当前 10 项元组）。

## 要做的（只改 `tests/support.py`）

1. `EXPECTED_DEBT_TOTAL: int = 36` → **37**。
2. `EXPECTED_DEBT_OUTSTANDING`：**先跑**下面这条把真实顺序打出来，再**照抄**进常量（顺序错就照实调）：

   ```
   py -X utf8 -c "from codist import review_debt; print([(r['artifact']['id'], r['artifact']['rev'], r['status']) for r in review_debt.outstanding('.')])"
   ```
   期望在末尾多一项 `("ARCH-0001", 37, "placeholder")`。
3. 注释里补一句：这次 +1 来自 ARCH rev37（supervisor_reconcile 转正）。

**不许**改成 `>=`、子集或从 `REVIEW-DEBT.json` 自身推导；仍是精确相等。

## 验收（落盘 `dispatch/M9/DEBT-PIN/run/02-debt-pin-37.out`）

```
py -X utf8 -m unittest tests.test_review_debt tests.test_review_debt_retro
py -X utf8 -m codist.review_debt check
```

两条 `exit=0`。不碰 `src/**`、`reviews/**`、`arch/**`，不跑全量套件，不写 Git/账本。落 `report.md`（`STATUS: done`）。
