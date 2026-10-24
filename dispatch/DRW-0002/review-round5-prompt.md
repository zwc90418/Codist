# 评审任务（第 5 轮）：只验 T05-R2 的修正与回归（只读）

你在评审 `F:\codist` 仓库（Windows）。**只读**：不得修改任何文件、不得执行写盘命令、不得联网、不得 `git commit`。

## 背景

- 第 4 轮你判**不能收**（4 条 p1）：`dispatch/DRW-0002/review-round4-codex.md`（先读它）。
- 督导逐条复现后裁决 `dispatch/DRW-0002/T05/ruling-r2.md`：F1–F8，fix-only。
- worker 已交 `4183732`（代码）+ `507d16e`（收据 §12）。本轮范围就是 `git diff f4755b2..HEAD`。
- 环境：`PYTHONPATH=src`，`python` = `E:\python\python.exe`。

## 你的任务

1. **F1**（已确认版本改账本）：`_ledger_drawing_state` + `_check_new_revision_pins_latest`。请复现第 4 轮的两侧：
   - 索引滞后（registry 只到 rev13）、块是账本已确认的 rev14、最新 PRD rev12 → **必须不报** `E_PRD_HASH_MISMATCH`；
   - 真升版 rev15 仍钉 rev11 → **必须报**。
   另外判：账本不可读时"不判、不加码"（F1 边界）是不是可接受的 fail-open；同 rev 改写不重复报码是否成立。
2. **F2**：`_closed_milestones` 用 `verified_events()`；裸 `{"seq":1,"type":"milestone.closed",...}` 一行必须让 `early` 变回 2。请判 message 与退出码是否对，以及"正例（已收口→放行）在 REQ-56 之前无法构造"这个说法是否成立（`milestone.closed` 不在 `EVENT_TYPES`）。
3. **F3**：plan 严格校验的覆盖面：条目不是对象、`id` 重复、`after` 缺失/非数组/含非字符串/指向自己/引用未声明 id、`milestones` 空数组。有没有漏的键（例如 `after` 是空数组、`milestones` 里 `id` 前后空格、重复 `after` 元素）？坏输入是否统一 `E_MILESTONE_UNKNOWN`、退出 2。
4. **F4**（`ownership.py`）：新增文件过 `_global_owner_drift`、目录 `created` 检查 `baseline` 覆盖路径。请判：
   - 有没有**新引入**的误伤（例如合法的新模块文件、`tests/fixtures/` 新文件、`docs/` 新文件、`writes` 已认领的新文件）；
   - 目录 `created` + `baseline=None` 时是否仍然放行（这条边界会不会被利用）；
   - 三条回归是否真的覆盖正例/负例。
5. **F5/F6/F7**：`scan` 对 `prd`/`scope` 形状的严格面（8 个反例）、BOOTSTRAP 三条件、坏 UTF-8 四处。有没有新漏：`scope.req_refs` 是 `[]`、`prd.hash` 缺失、`drawing_id` 缺失、`milestone` 缺失。
6. **F8**：三处测试修正是否真的不再空跑（386 写图、665 前提、838 不再拿实现码表当期望）。
7. **规模与副作用**：`prd_revision.py` 372 → **455 行**（> `ceilings.file_lines: 400`）；`tests/test_prd_revision.py` 930 → **1130 行**。合同没有测试例外，督导已把模块超限登记为 ratchet 例外（owner=supervisor，到期=rev15）。请判：本轮该不该拆、拆分是否要动合同（`architecture.modules`）、以及 455 行里有没有明显的可拆边界。
8. **回归**：`python -m unittest discover -s tests -t .`（应 653 OK / 0 skip）；两图 `drawing check`、`--stage list`、`scan --root .`、`milestones check` 全 0。

## 输出

- 分级 **p1 / p2 / p3**；每条给 `文件:行` + 一句问题 + 能跑的命令或最小反例 + 建议改法。
- 明确区分**本轮新引入**与**历史遗留**。
- 最后一行：`能收` 或 `不能收` + p1 清单。
