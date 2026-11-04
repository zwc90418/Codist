# 只读复审请求（第 11 轮三评 `round11c`：只复核 `load_milestone_ranks` 的严格化）

你是只读复审。仓库是当前工作目录（`-C` 已指到仓库根），**不要修改任何文件、不要写账本、不要联网取凭据**。
`{python}` 指本机 ≥3.12 的解释器；跑模块命令前设 `PYTHONPATH=<仓库根>/src`（仓库已装则不必）。
只读沙箱里做不了的事请如实写"没跑"，不要把没跑说成通过。

## 背景

上一轮（`round11b`）你判：P0 = 0、**P1 = 1**（只剩 `DRW-0002` EP-11 残留，属授权外）、
**P2 = 1**：`load_milestone_ranks` 没有拒绝重复里程碑 id / 非法 `after`，重复 id 会让两条里程碑拿到
相同序号，从而可能把“更晚的入口”错放成合法引用。

## 本轮只改这一处

`src/codist/drawing.py::load_milestone_ranks` 改成**严格读取**，任何一条不成立都返回空表（=先后不可证，
调用方拒绝），不再在非法输入上猜顺序：

- 文件读不到 / 不是合法 JSON；`milestones` 不是**非空**数组；
- 条目不是对象、缺 `id`、`id` **重复**；
- `after` 不是数组、元素不是非空字符串、指到未声明的前置；
- `after` 闭包**成环**；
- 划分不是**全序**（存在两条互不可比的里程碑）；
- 通过后序号 = 祖先个数（`rank(目标) < rank(本图)` 等价于“目标确是本图祖先”，相等即同里程碑）。

测试：`tests/test_entry_relabel.py::MilestoneRankTest`（真实划分是全序；重复 id / `after` 非数组 /
未声明前置 / 成环 / 并列 / 缺 id / 非数组 / 空数组 / 缺文件 → 空表）。

## 请复核

1. 你上一轮那条 P2 是否已修？**还有没有别的输入能让两条不同里程碑拿到相同或错误的序号**？
   （例如：`id` 为空串、`after` 里有重复项、自引用、超长链、`milestones` 里混入非对象）
2. 严格化有没有**误伤**真实仓库：`load_milestone_ranks(".")` 是否仍给出 M1=0 … M6=5？
   `DRW-0002` rev23（M1→M1）与 `DRW-0003` rev15（M2→M1）的 audit 是否仍为 0？
   `DRW-0001` 是否仍是 101（文件一字未动）？
3. `minimal_drawing` / `test_declaration_at2` 这类只带 `prd/`+`drawings/`+`ledger/`+`docs/` 的隔离副本
   会不会因为“划分表缺失”把 `@5` 引用误判？（现在是失败方向=拒，请确认不会把已注册图打红）
4. 本轮没有改 `E_ENTRY_RELABELED`、`ref.reason` 的其它判据，也没有动任何图纸/账本——若有其它回归请指出。

## 请跑的只读检查

```text
{python} -m unittest tests.test_entry_relabel
{python} -m codist.drawing audit drawings/DRW-0002.md --json
{python} -m codist.drawing audit drawings/DRW-0003.md --json
{python} -m codist.drawing audit drawings/DRW-0001.md --json
```

## 输出格式

1. **结论**：P0 / P1 / P2 数量；上一轮 P2 是否关闭；`DRW-0002` EP-11 是否仍算 P1 残留。
2. **逐条**：上一轮 P2 → 已修 / 未修 / 有残留 + 依据。
3. **新发现**（如有）：等级、位置、最小复现、建议。
4. **没跑成的检查**与原因。
