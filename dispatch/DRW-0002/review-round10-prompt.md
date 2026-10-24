# 评审任务（第 10 轮）：T06「doctor 与可移植性」R6 修后验收（只读）

你在评审 `F:\codist` 仓库（Windows）。**只读**：不得修改任何文件、不得执行写盘命令、不得联网、不得 `git commit`。
**不要读真实凭据文件**（`F:\_df_agent_home\dsh` 下的内容不在评审范围；只看仓库内夹具）。

## 背景

- 合同：`drawings/DRW-0002.md` rev14（`953991a6…`，账本 seq 60），钉 PRD-0001 rev11。
- 你第 9 轮判 **不能收**：1 条 p1（canonical 根层约束被 `_yaml_fields` 前置分支绕过）+ 2 条 p2（组合占位 `<A>-<B>`、豁免表恢复一条超出裁决字面）。原文见 `dispatch/DRW-0002/review-round9-codex.md`。
- 我的裁决 `dispatch/DRW-0002/T06/ruling-r6.md`（F1–F3）已发，worker 已修：代码 **`074a645`（T06-R6）**，收据追加 **§R6**（`da3767b`）。
- 本轮范围：`git diff 3156001..HEAD`。`3156001` 是我入册第 9 轮审查与 R6 裁决的督导提交，只碰 `dispatch/**`。
- 环境：`PYTHONPATH=src`，`python` = `E:\python\python.exe`。全量应 **702 tests OK / 0 skip**；`--all` 应 `清理 0 处，冻结 69 处`。

## 本轮验收口径（先读这条）

T06 是**启发式扫描器**，不是安全边界。已经登记并有 owner/到期日的口径边界：路径级豁免、F3 的文本级 false-negative、非 UTF-8 输入退 3、`due` 当天含。**这些不算 p1**。

本轮请只判三类：

1. **凭据漏报/误报**：在 `docs/`、`src/`、`tests/` 里按**现有口径**会被漏报的**真实形状**（配置赋值、YAML 记录、URL 查询参数、命令行参数）；
2. **门禁自相矛盾**：文档/收据声明的行为与实现不一致（这一条你前几轮抓得最准，继续）；
3. **新伤**：把已修好的反例改回去、越权改别的任务文件、把测试改成"实现怎么写就怎么断言"。

同一类的**格式变体**（缩进写法、组合占位、引号变体）如果只是把口径推到极值，请归 **p3/债务**并写清取舍，不要重复计 p1。

## 你的任务

1. **F1**：canonical 必须只由行式走查判。裁决列的反例（根层 1/2 空格、`\trecords`、`outer→records`、正常根层、数组式 `records/@0`+`kind`）逐条跑；`credential_state` 与 `doctor` 结论一致；确认 `_yaml_fields` 的 canonical 提前返回已删除（不是被绕到别处）。
2. **F2**：`<A>-<B>`、`{A}-{B}`、`%A%-%B%`、`$A$B` 要报；`<A>`、`{A}`、`%A%`、`$A`、`${A}` 不报；输出不回显值。
3. **F3**：豁免表 9 条、逐条 0 unused、`tests/test_dsh_bridge_rev22.py` 的 reason 写明恢复原因；`git diff 3156001..HEAD -- docs/PORTABILITY-EXEMPTIONS.json` 只动这一条。
4. **回归**：前两轮 23 条反例不得回退；`--all` 0 清理；全量 702；`doctor` 0；两图 `drawing check` 0；`ledger verify --full` 0；`plan --check` 0；`doctor.py`/`portability.py` ≤400 行；`dsh_bridge.py` 只动 `credential_state` 面。
5. **收据**：§R6 的 C 表、计数（69 处 / 13 文件 / 9 条、按码分类）、`scope_drift` 自审与实测是否一致；有出入按 p2/p3 计。

## 输出

- 分级 **p1 / p2 / p3**；每条给 `文件:行` + 一句问题 + 能跑的最小反例 + 建议改法。
- p1 只给上面三类。
- 最后一行：`能收` 或 `不能收` + p1 清单。
