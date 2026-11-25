<!-- preflight: task=M9-DEBT-PIN-3 drawing=- stage=build write=tests/support.py -->

# 小修：评审债常量 37/11 → 38/12

督导刚注册 **ARCH rev38**（`supervisor_queue` 转正，`arch.registered` seq 437），
`reviews/REVIEW-DEBT.json` 现在 **38 条、未清 12 条**（新增 `ARCH-0001 rev38` 占位债）。

## 要做的（只改 `tests/support.py`）

1. `EXPECTED_DEBT_TOTAL: int = 37` → **38**。
2. `EXPECTED_DEBT_OUTSTANDING`：先跑
   `py -X utf8 -c "from codist import review_debt; print([(r['artifact']['id'], r['artifact']['rev'], r['status']) for r in review_debt.outstanding('.')])"`
   把真实顺序打出来，再**照抄**进常量（末尾应多一项 `("ARCH-0001", 38, "placeholder")`）。
3. 注释补一句：本次 +1 来自 ARCH rev38（supervisor_queue 转正）。

不许改成 `>=`、子集或从 `REVIEW-DEBT.json` 自身推导；仍是精确相等。

## 验收（落盘 `dispatch/M9/DEBT-PIN/run/03-debt-pin-38.out`）

```
py -X utf8 -m unittest tests.test_review_debt tests.test_review_debt_retro
py -X utf8 -m codist.review_debt check
```

两条 `exit=0`。不碰 `src/**`、`reviews/**`、`arch/**`，不跑全量套件，不写 Git/账本。落 `report.md`（`STATUS: done`）。
