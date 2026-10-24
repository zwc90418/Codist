# 评审任务（第 13 轮）：T07 的 R3 修后验收（只读，只验这一处）

你在评审 `F:\codist` 仓库（Windows）。**只读**：不得修改任何文件、不得执行写盘命令、不得联网、不得 `git commit`。

## 背景

- 你第 12 轮判 **不能收**：1 条 p1（`## 处置` 下有两张同构表时，只读第一张，第二张的 `open` 行被静默忽略）+ 1 条 p3（收据残留"最后处置行覆盖"）。原文见 `dispatch/DRW-0002/review-round12-codex.md`。
- 我的裁决 `dispatch/DRW-0002/T07/ruling-r3.md` 已发，worker 已修：代码 **`d15171f`（T07-R3）**，收据追加 **§R3**（`0ee278b`）。
- 本轮范围：`git diff f310aa8..HEAD`。`f310aa8` 是我入册第 12 轮审查与 R3 裁决的督导提交。
- 环境：`PYTHONPATH=src`，`python` = `E:\python\python.exe`。全量应 **735 tests OK / 0 skip**。

## 你的任务（只验这一处，别再扩展口径）

1. **两张表两种顺序都要报**：第一张"已处置"+第二张 `open` → 报；第一张 `open`+第二张"已处置" → 报。
2. **不能因为多表就一律报**：两张表分别处置缺口 1 与 2（都处置好）→ 放行。
3. **回归**：C-01…C-06 首行仍是目标码；`--require-checks drawings/DRW-0002.md` = 0；两图 = 0；`ledger verify --full`、`portability --all`、`doctor` = 0；`drawing_relations.py` ≤400 行。
4. **收据**：§R3 是否如实；`receipt.md:71`/`:103` 的作废口径是否已清理；测试数是否按实测更新。
5. 越界：本轮只该动 `drawing_relations.py`、`test_drawing_relations.py`、收据三个文件。

## 输出

- 分级 **p1 / p2 / p3**；每条给 `文件:行` + 最小反例 + 建议改法。
- 最后一行：`能收` 或 `不能收` + p1 清单。
