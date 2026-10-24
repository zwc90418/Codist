# T07 收据：关系层与干跑门禁

> 结论：**T07 完成（含 R1/R2/R3 修轮）。** C-01…C-06 = **0/0/2/2/2/0**（C-03/C-04/C-05 按合同退 2，首行为目标码）；全量 **702 → 735 tests OK / 0 skip**；`drawing check --require-checks drawings/DRW-0002.md` 也 **pass/0**，六项检查器齐，注册锁打开。`scope_drift` 自审 **1 条**（`tests/test_drawing_contract.py`，R2/F1 裁决授权的一行；exit 2），过滤该文件后 **0 条**。
>
> 合同：`drawings/DRW-0002.md` rev14（`953991a67afbe233a59d71fc13601a82f07255663434110d73bc982c7fba8c12`，账本 seq 60），钉 PRD-0001 rev11。
> 开工基线 HEAD：**`a59eec3470564215aff72f15b529f4f1453d0934`**；实现提交 `435c578`（T07 首版）、`128d86c`（T07-R1）、`0495efb`（T07-R2）、`d15171f`（T07-R3），本收据随后提交。
> 环境：`{python}` = `E:\python\python.exe`（3.12.9）；`PYTHONPATH=F:\codist\src`；`PYTHONIOENCODING=utf-8`。

## 1. 交付物

| id | 交付 | 落点 |
|---|---|---|
| D-01 | `check_relations(block, findings, root=".")`：三条关系 | `src/codist/drawing_relations.py` |
| D-02 | 干跑门禁：缺失 / 缺口未处置 / 不是这一稿 / 已注册重复只判处置；**只判仓库真图** | 同一模块 |
| D-03 | baseline 额外约束：`must_not` 含“不得改实现”、交付物不许 `kind: "command"` | 同一模块 |
| D-04 | `tests/test_drawing_relations.py`（33 条）+ 六份夹具 | `tests/fixtures/relations/*.md` |

`drawing.py` 的 `CHECK_MODULES` 已登记 `drawing_relations#check_relations`，本任务**未改** `drawing.py`、`drawing_schema.py`、`drawing_checks.py`、`drawing_codes.py` 或码表。

**夹具支撑已删除**：R1 后不再有 `dispatch/DRW-9990/` 或 `dispatch/DRW-9002/`。六份夹具是“被检查对象”，不是要注册的图；干跑门禁对它们**整段跳过**（见 §4）。仓库没有任何新增 dry-run 文件。

## 2. C 表（真跑）

| C | 命令 | 退出码 | 首行 / 关键输出 |
|---|---|---|---|
| C-01 | `{python} -m unittest tests.test_drawing_relations` | **0** | `Ran 33 tests OK` |
| C-02 | `{python} -m codist.drawing check drawings/DRW-0002.md` | **0** | `pass` |
| C-03 | `{python} -m codist.drawing check tests/fixtures/relations/step-uses-later-entrypoint.md` | **2** | `E_STEP_USES_LATER_ENTRYPOINT /tasks/0/steps/0/run/cmd: …EP-02…T02…` |
| C-04 | `{python} -m codist.drawing check tests/fixtures/relations/baseline-without-mustnot.md` | **2** | `E_BASELINE_MUST_NOT /tasks/0/must_not: …T01…不得改实现…` |
| C-05 | `{python} -m codist.drawing check tests/fixtures/relations/milestone-not-ready.md` | **2** | `E_MILESTONE_NOT_READY /milestone: M2 的前置里程碑 M1 尚未收口` |
| C-06 | `{python} -m unittest tests.test_drawing_contract` | **0** | `Ran 38 tests OK` |

附：`drawings/DRW-0001.md` → **0** `pass`；`--require-checks drawings/DRW-0002.md` → **0** `pass`（六项齐）；`plan --check` 0；`ledger verify --full` 0（60 事件）；`portability check --all` 0（清理 0 处、冻结 69 处）。`baseline-with-mustnot.md` 用 `drawing check` 只报 `E_CONFIRMATION_MISSING`（与 baseline 无关；直接 `check_relations` 无 baseline 码）。

## 3. 三条关系口径与边界

### 3.1 命令归一化

- 去掉 `{python}` 前缀与 `-m`；把 `[ ... ]` 可选段整段删掉再切词。
- 入口签名 = 模块名 + 其后第一个非选项 token。
- 例：`{python} -m codist.drawing check drawings/DRW-0002.md [--stage list]` → `('codist.drawing','check')`；`{python} -m codist.doctor [--json]` → `('codist.doctor',)`。
- 步骤命中 = `steps[].run.cmd` 签名与入口 `invoke` 签名**相等**。签名只到“模块 + 子命令”，后续 flag 不参与比较（合同 §5.1 的字面口径）。

### 3.2 三条判据

| 码 | 判据 | 实现 |
|---|---|---|
| `E_STEP_USES_LATER_ENTRYPOINT` | 步骤命中的入口，其 `created_by` 不在该任务的依赖闭包里 | 闭包 = 自身 + `depends_on` 传递闭包 + `prerequisite` 里 `task_accepted(T<n>)` 的传递闭包；message 点名入口 id 与创建者任务 |
| `E_ENTRY_CREATED_TWICE` | 同一 `entrypoints[].id` 出现两个不同 `created_by` | 按 id 聚合 creators；同一 creator 的重复条目不报（合同只禁“两个不同 created_by”） |
| `E_MODULE_UNREACHABLE` | 模块 id 不出现在任何 wiring `from`/`to` 的 `module#attr` 左半 | 只看带 `#` 的端点；`entrypoint:EP-xx` 不算触达 |

### 3.3 已知 false-positive / false-negative

- **false-positive（保守）**：签名只看模块+子命令，所以 `codist.plan --write` 与 `codist.plan --check` 视为同一入口；这是合同 §5.1 的字面口径。
- **false-negative（共享 path_prefix）**：同一 `path_prefix` 的多个模块 id 被视为同一触达单元；`demo.domain` 被 wiring、`demo.cli` 共享同一 `path_prefix` → 不报 `E_MODULE_UNREACHABLE`；两个模块 `path_prefix` 不同且都未接线 → 两个都报。**这是合同待补口径**（R1/F2 已由督导入册，rev15 写进 T07 D-01），不是实现自由度。
- **false-negative（重复 creator）**：同一 entry id、同一 creator 的重复条目不报（合同明文只禁两个不同 creator）。
- **未实现 REQ-58**：不做双属主 / 跨图穿越 / `resolution_by`；`created_by` 仍是创建者任务 id。
- **baseline 全版本生效**：`@1`/`@2` 都判「`must_not` 含不得改实现」与「交付物不许 `kind: "command"`」；REQ-45 没有 `@1` 例外。为保 C-06，T01 的 `test_baseline_kind_is_accepted` 按裁决授权加了一行 `must_not`（见 §R2）。
- **baseline 交付物**：`deliverables[].kind == "command"` 也报 `E_BASELINE_MUST_NOT`。

## 4. 干跑门禁解析边界

- 文件：`<root>/dispatch/<drawing_id>/dry-run.md`；`root` 只由参数给，不看 cwd。
- **适用面（R1/F1）**：只有 `<root>/drawings/<drawing_id>.md` **存在**，且从该文件解析出的 `drawing_hash` 与当前块**相同**，才进入干跑判定。夹具图（`tests/fixtures/relations/**`）、临时 root、`--stage list` 的隔离块没有匹配的仓库图，**整段跳过**；只判关系与 baseline。
- **首次注册**：registry 或账本里没有同 `(drawing_id, revision, drawing_hash)` → 判“是不是这一稿” + 缺口处置；已注册重复只判缺口处置（DEC-08）。
- **缺失**：仓库真图且未注册 → `E_DRY_RUN_MISSING`；已注册重复且文件缺失时跳过（否则 T01 的干净副本/隔离夹具会被新门禁误伤）。
- **缺口枚举**：标题行含“缺口”或 `gap`（不分大小写）的段落里，`^\s*(\d+)[.、)]\s+\S` 的行。**编号重复**（同段同一编号多次出现）→ `E_DRY_RUN_OPEN`，message“编号重复，无法判定逐条处置”。
- **处置表**：扫描整份记录，把所有表头含“处置”或 `disposition` 的表格都收进来；**同一编号的所有行汇总后从严**——任一行处置为空/含 `未处置`/`待定`/`TODO`/`open`，该缺口即未处置（不允许多表/多行互相覆盖）。没有缺口段落 = 零缺口 = 不报 `E_DRY_RUN_OPEN`（不是“没记录”，文件仍必须存在）。
- **稿次 token 边界**：未注册时正文必须含独立 token `rev<revision>`（`(?<![0-9A-Za-z])rev<n>(?![0-9])`）或 `drawing_hash` 前 8 位；`rev1` 不命中 `rev10`/`rev12`，也不命中 `rev-1`，否则 `E_DRY_RUN_OPEN`（message“不是这一稿”）。
- 真实 `dispatch/DRW-0002/dry-run.md` 与 `DRW-0001/dry-run.md` 都通过；夹具图不判干跑，因此 C-03/C-04/C-05 不会额外出现 `E_DRY_RUN_MISSING`。
- 解析是行级的：不识别代码围栏与嵌套表格；重复编号按**编号重复**报 `E_DRY_RUN_OPEN`，同一编号多行处置（含多张处置表）**全体汇总后从严**判定（任一行未处置即未处置）。

## 5. 条数与改动

| 项 | 值 |
|---|---|
| 修前全量 | **702 tests OK / 0 skip**（T06 收口实测） |
| 修后全量 | **735 tests OK / 0 skip**（+33；R2 时 733，R3 新增 2 条多表用例） |
| 本任务改动（不含 dispatch 收据/裁决） | **9 files, +2079 行**：模块 399 行、测试 396 行、六夹具 1283 行、T01 测试 1 行（裁决授权） |
| 新模块 | `src/codist/drawing_relations.py`（399 行，< 400） |
| 夹具 | 六份 `tests/fixtures/relations/*.md`；**无** `dispatch/<夹具 id>/dry-run.md` |

## 6. `scope_drift` 自审

基线 = 开工 HEAD `a59eec3`：

```powershell
$base = a59eec3470564215aff72f15b529f4f1453d0934
git worktree add F:\codist-t07-base $base
git diff $base HEAD > F:\codist-t07-base\t07.diff
cd F:\codist-t07-base
{python} -m codist.scope_drift check --diff t07.diff --drawing drawings/DRW-0002.md --task T07 --root .
```

结果：**exit 2，1 条**，只有 `tests/test_drawing_contract.py:304`（T01 的路径，R2/F1 裁决授权的一行）。把它从 diff 过滤后（`git diff … -- . ':(exclude)tests/test_drawing_contract.py'`）**0 条**；T07 自己的模块、模块测试、六份 `created` 夹具全部在声明面内，无 `dispatch/` 支撑文件、无其他跨任务改动。

## 7. 风险与债务

1. **共享 path_prefix 口径**：见 §3.3；已按 R1/F2 写成“合同待补口径”，并有两条测试（共享前缀不报、不同前缀且都未接线各报）。rev15 应把它写进 T07 D-01。
2. **baseline 全版本生效**：`@1`/`@2` 都判。为保 C-06，T01 的 `test_baseline_kind_is_accepted` 按 R2/F1 授权加了一行 `must_not`；`scope_drift` 会把这一条单列为“授权跨任务改动”，不是 T07 越界。
3. **已注册重复缺 dry-run 跳过**：DEC-08 的口径；否则 T01 的干净副本/隔离夹具会被新门禁误伤。AC-60 的“没有 dry-run”负例由仓库真图/未注册块证明。
4. **干跑门禁只判仓库真图**：夹具与临时根不判；AC-60 的“真图”语义由 `drawings/<id>.md` + hash 相同保证。若未来用 `--root` 指向仓库外的真图，需要那个 root 里也有 `drawings/<id>.md`。
5. **干跑解析是行级启发式**：无缺口段落视为零缺口；代码围栏内编号也会被枚举；处置表可有多张，全部汇总后从严（R3）。
6. **C-04 正例的 `drawing check`**：`baseline-with-mustnot.md` 不带 confirmation，`drawing check` 只报 `E_CONFIRMATION_MISSING`（与 baseline 无关）；`check_relations` 直喂无 `E_BASELINE_MUST_NOT`。这是为了避免测试运行把假图注册进真账本。
7. **六项检查器已齐**：`--require-checks drawings/DRW-0002.md` 现在 0；注册锁打开，后续新 revision 的注册门禁会实际生效。

## §R1 第 1 轮复核修复

> 依据 `dispatch/DRW-0002/T07/ruling-r1.md`；代码提交 `128d86c`（T07-R1），本收据随后提交。

### R1.1 F1：干跑门禁只判仓库真图

- **改法**：`_check_dry_run` 先过 `_is_repo_drawing(block, root)`：`<root>/drawings/<drawing_id>.md` 存在、可解析、且其 `drawing_hash` 与当前块相同。不满足即**整段跳过**（夹具图、临时 root、`--stage list` 隔离块）；满足才判缺失/缺口/稿次。
- **删除**：`dispatch/DRW-9990/dry-run.md` 与 `dispatch/DRW-9002/dry-run.md` 两个目录已删除；仓库不再有夹具支撑 dry-run。
- **测试**：`test_not_a_repo_drawing_skips_dry_run`（无 `drawings/<id>.md` → 不报）、`test_different_repo_drawing_hash_skips_dry_run`（hash 不同 → 不报）、`test_missing_dry_run_is_reported`（hash 相同、无文件 → 报）、`test_missing_file_uses_root_not_cwd`，以及原有缺/处置/稿次/已注册重复用例。
- **结果**：C-03/C-04/C-05 首行仍分别为 `E_STEP_USES_LATER_ENTRYPOINT` / `E_BASELINE_MUST_NOT` / `E_MILESTONE_NOT_READY`；不再有额外 `E_DRY_RUN_MISSING`（夹具图不判干跑）。

### R1.2 F2：共享 path_prefix 口径入册

- 口径：同一 `path_prefix` 的多个模块 id 视为同一触达单元；不同 `path_prefix` 且都未接线 → 各自报 `E_MODULE_UNREACHABLE`。
- 测试：`test_shared_prefix_module_is_reachable`、`test_two_unwired_modules_with_different_prefixes_are_both_reported`。
- 收据 §3.3 已写成“**合同待补口径**”，不是实现自由度；rev15 由督导写进 T07 D-01。

### R1.3 F3：复跑与收据

- **C 表（R1 完成时）**：C-01 0（24 tests）、C-02 0 `pass`、C-03 2 首行 `E_STEP_USES_LATER_ENTRYPOINT`、C-04 2 首行 `E_BASELINE_MUST_NOT`、C-05 2 首行 `E_MILESTONE_NOT_READY`、C-06 0（38 tests）。
- **全量（R1 完成时）**：**726 tests OK / 0 skip**；R2 后 733，R3 后 735（见 §R3）。
- **六项**：`--require-checks drawings/DRW-0002.md` = `pass/0`；`drawings/DRW-0001.md` = `pass/0`。
- **其它门禁**：`plan --check` 0；`ledger verify --full` 0（60 事件）；`portability --all` 0（清理 0 处、冻结 69 处）。
- **`scope_drift`**：基线 `a59eec3` → **0 条**；无 `dispatch/` 支撑文件、无跨任务改动。
- **条数口径**：修前 702（T06 收口实测），R1 +24 = 726；R2 再 +7 = 733；R3 再 +2 = 735。不再写“派工书 §7 的 691”。

R1 完成。

## §R2 第 11 轮复核修复

> 依据 `dispatch/DRW-0002/review-round11-codex.md` 与 R2 裁决；代码提交 `0495efb`（T07-R2），本收据随后提交。

### R2.1 F1：baseline 约束对所有 schema 版本生效

- **改法**：删掉 `_check_baseline` 里按 `schema_version` 跳过的分支；`kind == "baseline"` 一律判「`must_not` 含不得改实现」与「`deliverables[].kind != "command"`」。
- **授权改动**：`tests/test_drawing_contract.py:test_baseline_kind_is_accepted` **只加一行** `block["tasks"][0]["must_not"] = ["不得改实现"]`；未改期望、未改 `minimal_drawing`、未动 `tests/drawing_support.py`。
- **测试**：`test_baseline_at1_is_judged`（@1 缺 must_not 报）、`test_baseline_at1_gets_both_findings`（@1 空 must_not + command → 两个 `E_BASELINE_MUST_NOT`）；C-06 仍 38 tests OK。
- **结果**：p1-1 的 `@1` 反例从 `[]` 变为两个 `E_BASELINE_MUST_NOT`；`@2` 对照不变。

### R2.2 F2：编号与处置重复按最严格判

- **缺口编号重复**：`_gaps` 不再去重；`_check_dry_run` 发现 `len(numbers) != len(set(numbers))` → `E_DRY_RUN_OPEN`，message“编号重复，无法判定逐条处置”。
- **处置表同号多行**：`_dispositions` 返回 `dict[int, list[str]]`；任一行空/含 `未处置`/`待定`/`TODO`/`open`，该缺口即未处置，不再“最后一行覆盖”。
- **测试**：`test_duplicate_disposition_rows_use_the_strictest`、`test_duplicate_gap_numbers_are_reported`、`test_gap_two_without_disposition_is_reported`（编号 1、2 只处置 1 → 报 2）。

### R2.3 F3：`rev<revision>` 的 token 边界

- **改法**：未注册稿次匹配改为 `(?<![0-9A-Za-z])rev{revision}(?![0-9])`；`drawing_hash` 前 8 位匹配保持不变。
- **测试**：`test_rev10_does_not_match_rev1`、`test_rev1_token_matches_rev1`、`test_rev_dash_one_does_not_match_rev1`。
- **结果**：`rev1` 块 + `rev10`/`rev-1` 记录 → “不是这一稿”；`rev1` 正常 token → 不报。

### R2.4 复跑

| 项 | 结果 |
|---|---|
| C-01 `tests.test_drawing_relations` | **0**，`Ran 31 tests OK` |
| C-02 `drawing check drawings/DRW-0002.md` | **0** `pass` |
| C-03 / C-04 / C-05 | **2 / 2 / 2**，首行仍是三个目标码 |
| C-06 `tests.test_drawing_contract` | **0**，`Ran 38 tests OK` |
| 全量 | **733 tests OK / 0 skip** |
| `--require-checks drawings/DRW-0002.md` | **0** `pass` |
| `drawings/DRW-0001.md` | **0** `pass` |
| `plan --check` / `ledger verify --full` / `portability --all` | 0 / 0（60 事件）/ 0（清理 0、冻结 69） |
| `scope_drift`（基线 `a59eec3`） | **2**：仅 `tests/test_drawing_contract.py:304`（T01 路径，R2 授权一行）；过滤该文件后 **0** |

R2 完成。

## §R3 第 12 轮复核修复

> 依据 `dispatch/DRW-0002/review-round12-codex.md` 与 R3 裁决；代码提交 `d15171f`（T07-R3），本收据随后提交。

### R3.1 F1：处置表全部汇总后从严判

- **改法**：`_dispositions` 不再“找到第一张含处置列的表就返回”；现在扫描整份记录，收集**所有**表头含“处置”或 `disposition` 的表格，把同一编号的所有行汇总到 `dict[int, list[str]]`。`_check_dry_run` 对任一行空/含 `未处置`/`待定`/`TODO`/`open` 即报未处置。
- **数据行不误当表头**：数据行 `| 1 | 已处置 |` 也含“处置”；只有第一格**非纯数字**的行才作表头，避免把数据行当成新表。
- **测试**：`test_two_tables_any_open_row_wins`（第一张已处置/第二张 open 与反向各一条，均报）、`test_two_tables_with_separate_gaps_are_clean`（两张表分别处置缺口 1、2 → 不报）。
- **结果**：多表顺序不再影响判定；只处置部分缺口仍报缺号。

### R3.2 F2：收据作废口径清理

- §4 的“最后处置行覆盖”改为“全部处置表汇总、从严判定”；§7 的“重复编号按最后处置行”改为“处置表可有多张，全部汇总后从严”。
- D-04 测试数更新为 **33**；§5 改为 735 tests（R3 新增 2 条多表用例）。
- §R1 标为历史快照（R1 完成时 726），§R2 标为 R2 完成时 733；最终以 §R3 的 735 为准。

### R3.3 复跑

| 项 | 结果 |
|---|---|
| C-01 `tests.test_drawing_relations` | **0**，`Ran 33 tests OK` |
| C-02 `drawing check drawings/DRW-0002.md` | **0** `pass` |
| C-03 / C-04 / C-05 | **2 / 2 / 2**，首行仍是三个目标码 |
| C-06 `tests.test_drawing_contract` | **0**，`Ran 38 tests OK` |
| 全量 | **735 tests OK / 0 skip** |
| `--require-checks drawings/DRW-0002.md` | **0** `pass` |
| `drawings/DRW-0001.md` | **0** `pass` |
| `plan --check` / `ledger verify --full` / `portability --all` | 0 / 0（60 事件）/ 0（清理 0、冻结 69） |
| `scope_drift`（基线 `a59eec3`） | **1 条**：仅 `tests/test_drawing_contract.py:304`（T01 路径，R2/F1 授权的一行）；R3-only 基线 `f310aa8` 为 **0** |

R3 完成。

T07 回执结束。
