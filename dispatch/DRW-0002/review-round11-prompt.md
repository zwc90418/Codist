# 评审任务（第 11 轮）：T07「关系层与干跑门禁」整体审查（只读）

你在评审 `F:\codist` 仓库（Windows）。**只读**：不得修改任何文件、不得执行写盘命令、不得联网、不得 `git commit`。

## 背景

- 合同：`drawings/DRW-0002.md` rev14（`953991a6…`，账本 seq 60），钉 PRD-0001 rev11。T07 的 D-01/D-02/D-03 见机器块（`tasks[6]`）。
- 已交付：T01–T06（全部复核通过）；**本轮 T07「关系层与干跑门禁」**（REQ-43/44，AC-59/60）。
- 任务书 `dispatch/DRW-0002/T07/prompt.md`（§5 的判定口径是督导钉的）；收据 `dispatch/DRW-0002/T07/receipt.md`（含 §R1）；我的裁决 `dispatch/DRW-0002/T07/ruling-r1.md`。
- 本轮范围：`git diff a59eec3..HEAD`（`435c578`、`8f0dc9f`、`da8a099`、`128d86c` + 收据）。
- 环境：`PYTHONPATH=src`，`python` = `E:\python\python.exe`。全量应 **726 tests OK / 0 skip**。
- 关键：`drawing_relations` 是**第六项**检查器，它一到位注册锁就打开（`--require-checks` 从红转绿）。所以这轮要特别小心"为了夹具方便而放宽判据"。

## 你的任务

1. **三条关系判据的正确性**（自己造块直喂 `check_relations`，不要只看测试）：
   - `E_STEP_USES_LATER_ENTRYPOINT`：入口签名 = 模块 + 第一个非选项 token。造反例：①依赖闭包里没有创建者 → 报；②`depends_on` 或 `prerequisite` 里补上 → 不报；③签名相同但只是 flag 不同（`codist.plan --write` vs `--check`）→ 按口径视为同一入口，判这是否合理；④步骤是 `unittest` 命令而入口是 `codist.*` → 不应误报。
   - `E_ENTRY_CREATED_TWICE`：同一 id 两个不同 `created_by` → 报并点名两个创建者；同一 creator 重复条目的处置是否与合同一致。
   - `E_MODULE_UNREACHABLE`：`path_prefix` **归并**口径（同一前缀的多个模块视为一个触达单元）是否在收据里说清、是否与 `drawings/DRW-0001.md`/`DRW-0002.md` 的现实一致；造反例：两个不同前缀、都没 wiring → 都应报。
2. **干跑门禁的适用面**（R1 刚改）：只在 `<root>/drawings/<drawing_id>.md` 存在且 hash 相同时判。请自己造三个临时 root：无文件 / 有文件但 hash 不同 / 有文件且 hash 相同（无 dry-run）——前两个不报、第三个报 `E_DRY_RUN_MISSING`。再验：真实两图（0001/0002）仍 `pass`；`--stage list` 不被误伤。
3. **缺口解析**：缺口编号枚举、处置表（表头含"处置"/`disposition`）、`未处置`/`待定`/`TODO`/`open`、重复编号、没有缺口段落、已注册重复只判处置。造 5 个临时 dry-run 文件跑一遍，判是否有"看起来处置了其实没处置"的漏洞。
4. **baseline 约束**：`must_not` 含"不得改实现"才放行；`deliverables` 有 `kind: "command"` → 报；`@1` 跳过是否与合同一致（合同只说 kind 闭集，没说 `@1` 豁免）。
5. **夹具诚实性**：六份 `tests/fixtures/relations/*.md` 是否真的只撞目标码；`baseline-with-mustnot.md` 的"放行"是怎么证明的（CLI 会报 `E_CONFIRMATION_MISSING`，这是否算"放行"）；有没有为了绿而写的假记录（R1 已删掉两份 `dispatch/DRW-9xxx/dry-run.md`，确认没有残留）。
6. **无伤**：`drawing.py`、`drawing_schema.py`、`drawing_checks.py`、`drawing_codes.py`、码表、共享夹具 `tests/drawing_support.py` 是否未动；两图 `drawing check`、`--require-checks`、`plan --check`、`ledger verify --full`、`portability --all`、`doctor` 是否全 0；`drawing_relations.py` ≤400 行；`scope_drift` 自审是否 0。
7. **收据**：§1/§3/§4 的口径与实现是否一致；§R1 是否如实写了删掉的两个目录与复跑结果；§7 有没有已经作废的条目没删。

## 输出

- 分级 **p1 / p2 / p3**；每条给 `文件:行` + 一句问题 + 能跑的最小反例 + 建议改法。
- 明确区分**实现缺陷**、**合同/口径问题**（要改 `drawings/**` 或督导钉的口径）、**测试/夹具问题**。
- 最后一行：`能收` 或 `不能收` + p1 清单。
