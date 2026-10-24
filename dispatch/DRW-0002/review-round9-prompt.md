# 评审任务（第 9 轮）：T06「doctor 与可移植性」R5 修后验收（只读）

你在评审 `F:\codist` 仓库（Windows）。**只读**：不得修改任何文件、不得执行写盘命令、不得联网、不得 `git commit`。
**不要读真实凭据文件**（`F:\_df_agent_home\dsh` 下的内容不在评审范围；只看仓库内夹具）。

## 背景

- 合同：`drawings/DRW-0002.md` rev14（`953991a6…`，账本 seq 60），钉 PRD-0001 rev11。
- 你第 8 轮判 **不能收**：2 条实现 p1（F1 tab 排除无效、F3 占位前缀截断）+ 2 条 p2（豁免表冻结了 `subTest(token=…)` 的误报、canonical 是根路径还是最近祖先有歧义）+ 1 条 p3（收据把 `due` 写成"到期即拒"）。原文见 `dispatch/DRW-0002/review-round8-codex.md`。
- 我的裁决 `dispatch/DRW-0002/T06/ruling-r5.md`（F1–F4）已发，worker 已修：代码 **T06-R5 提交**，收据追加 **§R5**。
- 本轮范围：`git diff 493f273..HEAD`。`493f273` 是我入册第 8 轮审查与 G-38 的督导提交，只碰 `dispatch/**`。
- 环境：`PYTHONPATH=src`，`python` = `E:\python\python.exe`。

## 你的任务：只验 R5 是否真修 + 有没有新伤

1. **F1 canonical = 根路径 + tab 出局**：
   - 空格+tab 混合缩进、记录键前 tab、纯 tab 父层 → 全部 `unset`；
   - `outer:` 下再套 `records:` 再记录键 → `unset`（根路径口径）；
   - 正常 `records:` + 两空格 + 键 → 仍 `set`；带引号的键 → `set`；
   - `doctor` 与 `credential_state` 结论必须一致；再试重复 `records` 与键后尾随空格。
2. **F2 占位必须整 token 判**：`password=<VAR>-R7`、`{VAR}-R7`、`$VAR-R7`、`${VAR}-R7`、`%VAR%-R7` 都要报；纯占位 `<VAR>`、`{VAR}`、`$VAR`、`${VAR}`、`%VAR%` 都不报；`password="set"`、`url?token=&x=1` 仍不报；输出不得回显值。顺手找漏：`password=<VAR>-R7&x=1`、`token={A}-{B}`、`secret=%A%-%B%`。
3. **F3 撤销冻结**：`tests/test_contract_checklist.py` 的 `subTest(token=…)` 已改名；该文件**不应**再出现在 `docs/PORTABILITY-EXEMPTIONS.json`；`--all` 应 `清理 0 处，冻结 <实测>`；确认改名只动了关键字名、断言与期望没变（`git diff 493f273..HEAD -- tests/test_contract_checklist.py`）。
4. **F4 收据措辞**：`due` 语义写成"有效至 2026-11-06（含当天），11-07 起拒绝"；§R5 与 §8 一致。
5. **不计入 p1 但请判**：`with self.subTest(ref=token):` 是否还会被别处规则命中；豁免表条数与命中数是否与实测一致（逐条 0 unused）。
6. **新伤**：R5 是否碰了授权外文件（授权清单见 ruling §2，含**仅一行**的 `tests/test_contract_checklist.py`）；`AGENTS.md`、图纸、PRD、账本是否未动；全量、`doctor`、`portability --all`、两图 `drawing check`、`plan --check`、`ledger verify --full` 是否全 0；`doctor.py` / `portability.py` 行数是否仍 ≤400；上一轮 13 条反例是否回退。
7. **残余风险**：§R5 列的边界是否成立、有没有漏的。

## 输出

- 分级 **p1 / p2 / p3**；每条给 `文件:行` + 一句问题 + 能跑的最小反例 + 建议改法。
- 明确区分**实现缺陷**（本轮该修）与**合同/口径问题**（要改 `drawings/**`、码表或督导钉的口径）。
- 最后一行：`能收` 或 `不能收` + p1 清单。
