# 评审任务（第 12 轮）：T07 的 R2 修后验收（只读）

你在评审 `F:\codist` 仓库（Windows）。**只读**：不得修改任何文件、不得执行写盘命令、不得联网、不得 `git commit`。

## 背景

- 合同：`drawings/DRW-0002.md` rev14（`953991a6…`），T07 = 关系层 + 干跑门禁 + baseline 约束。
- 你第 11 轮判 **不能收**：2 条 p1（baseline 擅自加 `@1` 豁免；重复编号/处置覆盖掩盖未处置缺口）+ 2 条 p2。原文见 `dispatch/DRW-0002/review-round11-codex.md`。
- 我的裁决 `dispatch/DRW-0002/T07/ruling-r2.md`（F1–F4）已发，worker 已修：代码 **`0495efb`（T07-R2）**，收据追加 **§R2**。
- 本轮范围：`git diff 3601393..HEAD`。`3601393` 是我入册第 11 轮审查与 R2 裁决的督导提交，只碰 `dispatch/**`。
- 环境：`PYTHONPATH=src`，`python` = `E:\python\python.exe`。全量应 **733 tests OK / 0 skip**。

## 验收口径（先读）

T07 是**图纸的图级判据**，不是完备的图论证明。已经由我裁决、写进收据的边界（不算 p1）：`path_prefix` 归并的 false-negative、签名只到"模块+子命令"、夹具正例只证明 `check_relations` 放行（CLI 会报 `E_CONFIRMATION_MISSING`）、干跑解析是行级启发式。

本轮只判三类 p1：

1. **判据能被绕过**：造块/造 dry-run 记录让某条规则静默放行（例如刚修的三处之外的同类路径）；
2. **门禁自相矛盾**：合同/收据声明的行为与实现不一致；
3. **新伤**：把已修的反例改回去、越权改别的任务文件、把测试改成跟随实现。

## 你的任务

1. **F1**：`@1` 与 `@2` 的 baseline 任务都判两条约束；`tests/test_drawing_contract.py` 只加了 `must_not` 一行（确认没改期望）；`minimal_drawing` 未动。
2. **F2**：缺口编号重复 → 报；处置同号多行任一行未处置 → 报；编号 1、2 只处置 1 → 报 2。
3. **F3**：`rev1` 块 + `rev10` 记录 → 报；+ `rev1` 记录 → 不报；+ `rev-1` → 报；hash 前 8 位匹配仍有效。
4. **回归**：C-01…C-06（首行仍是目标码）；`--require-checks drawings/DRW-0002.md` = 0；两图 = 0；`plan --check`、`ledger verify --full`、`portability --all`、`doctor` = 0；`drawing_relations.py` ≤400 行；`scope_drift` 自审（基线 `a59eec3`）逐条对得上（这轮应多一条 `tests/test_drawing_contract.py`，属裁决授权的跨任务改动）。
5. **收据**：§R2 是否如实（授权的一行、复跑、`scope_drift` 点名）；§3.3/§4 是否已按新口径改写；有没有作废条目残留。

## 输出

- 分级 **p1 / p2 / p3**；每条给 `文件:行` + 一句话 + 最小反例 + 建议改法。
- 最后一行：`能收` 或 `不能收` + p1 清单。
