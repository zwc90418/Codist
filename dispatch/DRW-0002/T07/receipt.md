# T07 收据：关系层与干跑门禁

> 结论：**T07 完成。** C-01…C-06 = **0/0/2/2/2/0**（C-03/C-04/C-05 按合同退 2，首行为目标码）；全量 **702 → 723 tests OK / 0 skip**；`drawing check --require-checks drawings/DRW-0002.md` 也 **pass/0**，六项检查器齐，注册锁打开。`scope_drift` 自审 **0 条**。
>
> 合同：`drawings/DRW-0002.md` rev14（`953991a67afbe233a59d71fc13601a82f07255663434110d73bc982c7fba8c12`，账本 seq 60），钉 PRD-0001 rev11。
> 开工基线 HEAD：**`a59eec3470564215aff72f15b529f4f1453d0934`**；代码提交 `435c578`（T07 C-01/C-03/C-04/C-05），本收据随后提交。
> 环境：`{python}` = `E:\python\python.exe`（3.12.9）；`PYTHONPATH=F:\codist\src`；`PYTHONIOENCODING=utf-8`。

## 1. 交付物

| id | 交付 | 落点 |
|---|---|---|
| D-01 | `check_relations(block, findings, root=".")`：三条关系 | `src/codist/drawing_relations.py` |
| D-02 | 干跑门禁：缺失 / 缺口未处置 / 不是这一稿 / 已注册重复只判处置 | 同一模块 |
| D-03 | baseline 额外约束：`must_not` 含“不得改实现”、交付物不许 `kind: "command"` | 同一模块 |
| D-04 | `tests/test_drawing_relations.py`（21 条）+ 六份夹具 | `tests/fixtures/relations/*.md` |

`drawing.py` 的 `CHECK_MODULES` 已登记 `drawing_relations#check_relations`，本任务**未改** `drawing.py`、`drawing_schema.py`、`drawing_checks.py`、`drawing_codes.py` 或码表。

### 夹具支撑（不是 T07 产物）

C-03/C-04/C-05 用默认 root，且三份夹具都是**未注册**图纸；严格按“首次注册必须有 dry-run”判，会先出 `E_DRY_RUN_MISSING`，遮住目标码。为让夹具“只撞目标码”而不放宽规则，新增两份**夹具支撑** dry-run：

- `dispatch/DRW-9990/dry-run.md`：六份 relations 夹具共用 `drawing_id=DRW-9990, revision=1`；含 `rev1`、一条缺口与“已处置”行。
- `dispatch/DRW-9002/dry-run.md`：T02 的 `tests/fixtures/owners/owner-conflict.md` 用；否则 `E_DRY_RUN_MISSING` 会遮住它要证明的 `E_OWNER_DUPLICATE`。

这两份都不是 `dispatch/DRW-0002/dry-run.md`，不是 T07 交付物，也没有改动真实图纸的 dry-run。它们不在机器块 `created` 里（图纸已冻结）；`scope_drift` 对 `dispatch/` 新文件不判越界。若评审认为夹具支撑也应显式声明，建议 rev15 在 `created` 里补条目或把夹具根改到 `--root`。

## 2. C 表（真跑）

| C | 命令 | 退出码 | 首行 / 关键输出 |
|---|---|---|---|
| C-01 | `{python} -m unittest tests.test_drawing_relations` | **0** | `Ran 21 tests OK` |
| C-02 | `{python} -m codist.drawing check drawings/DRW-0002.md` | **0** | `pass` |
| C-03 | `{python} -m codist.drawing check tests/fixtures/relations/step-uses-later-entrypoint.md` | **2** | `E_STEP_USES_LATER_ENTRYPOINT /tasks/0/steps/0/run/cmd: …EP-02…T02…` |
| C-04 | `{python} -m codist.drawing check tests/fixtures/relations/baseline-without-mustnot.md` | **2** | `E_BASELINE_MUST_NOT /tasks/0/must_not: …T01…不得改实现…` |
| C-05 | `{python} -m codist.drawing check tests/fixtures/relations/milestone-not-ready.md` | **2** | `E_MILESTONE_NOT_READY /milestone: M2 的前置里程碑 M1 尚未收口` |
| C-06 | `{python} -m unittest tests.test_drawing_contract` | **0** | `Ran 38 tests OK` |

附：`{python} -m codist.drawing check drawings/DRW-0001.md` → **0** `pass`；`--require-checks drawings/DRW-0002.md` → **0** `pass`（六项齐）；`baseline-with-mustnot.md` 用 `drawing check` 只报 `E_CONFIRMATION_MISSING`（与 baseline 无关；直接 `check_relations` 无 baseline 码）；`entrypoint-created-twice.md` / `module-unreachable.md` 的 `check_relations` 直喂结果见 §3。

## 3. 三条关系口径与边界

### 3.1 命令归一化

- 去掉 `{python}` 前缀与 `-m`；把 `[ ... ]` 可选段整段删掉再切词。
- 入口签名 = 模块名 + 其后第一个非选项 token。
- 例：`{python} -m codist.drawing check drawings/DRW-0002.md [--stage list]` → `('codist.drawing','check')`；`{python} -m codist.doctor [--json]` → `('codist.doctor',)`。
- 步骤命中 = `steps[].run.cmd` 签名与入口 `invoke` 签名**相等**。签名只到“模块 + 子命令”，后续 flag 不参与比较（合同口径）。

### 3.2 三条判据

| 码 | 判据 | 实现 |
|---|---|---|
| `E_STEP_USES_LATER_ENTRYPOINT` | 步骤命中的入口，其 `created_by` 不在该任务的依赖闭包里 | 闭包 = 自身 + `depends_on` 传递闭包 + `prerequisite` 里 `task_accepted(T<n>)` 的传递闭包；message 点名入口 id 与创建者任务 |
| `E_ENTRY_CREATED_TWICE` | 同一 `entrypoints[].id` 出现两个不同 `created_by` | 按 id 聚合 creators；同一 creator 的重复条目不报（合同只禁“两个不同 created_by”） |
| `E_MODULE_UNREACHABLE` | 模块 id 不出现在任何 wiring `from`/`to` 的 `module#attr` 左半 | 只看带 `#` 的端点；`entrypoint:EP-xx` 不算触达 |

### 3.3 已知 false-positive / false-negative

- **false-positive（保守）**：签名只看模块+子命令，所以 `codist.plan --write` 与 `codist.plan --check` 视为同一入口；这是合同 §5.1 的字面口径。
- **false-negative（共享 path_prefix）**：为兼容 T01 的 `minimal_drawing`（`demo.domain` 与 `demo.cli` 共用 `src/codist/demo`，只 wiring 了 `demo.domain#run`），同一 `path_prefix` 的模块被视为同一触达单元；两个模块同前缀时，只 wiring 其中一个不会报 `E_MODULE_UNREACHABLE`。这是为了 C-06 不误伤既有合同夹具而保留的边界，收据明确不声称覆盖该形状。
- **false-negative（重复 creator）**：同一 entry id、同一 creator 的重复条目不报（合同明文只禁两个不同 creator）。
- **未实现 REQ-58**：不做双属主 / 跨图穿越 / `resolution_by`；`created_by` 仍是创建者任务 id。
- **baseline @1**：`@1` 是只读兼容，不判 baseline 额外约束；`@2` 才判。C-04 的夹具是 `@2`，`test_drawing_contract.test_baseline_kind_is_accepted`（`@1`）仍绿。
- **baseline 交付物**：`deliverables[].kind == "command"` 也报 `E_BASELINE_MUST_NOT`；这是合同“交付物不许是可执行命令类”的落点。

## 4. 干跑门禁解析边界

- 文件：`<root>/dispatch/<drawing_id>/dry-run.md`；`root` 只由参数给，不看 cwd。
- **首次注册**：registry 或账本里没有同 `(drawing_id, revision, drawing_hash)` → 判“是不是这一稿” + 缺口处置；已注册重复只判缺口处置（DEC-08）。
- **缺失**：只有未注册的首次注册报 `E_DRY_RUN_MISSING`；已注册重复且文件缺失时跳过（否则 T01 的干净副本/隔离夹具会被新门禁误伤，违背 DEC-08 的“重复校验不重判”）。
- **缺口枚举**：标题行含“缺口”或 `gap`（不分大小写）的段落里，`^\s*(\d+)[.、)]\s+\S` 的行；编号去重。没有缺口段落 = 零缺口 = 不报 `E_DRY_RUN_OPEN`（不是“没记录”，文件仍必须存在）。
- **处置表**：表头任一格含“处置”或等于 `disposition`；第一格数字匹配缺口编号；处置空、含 `未处置`/`待定`/`TODO`/`open` → `E_DRY_RUN_OPEN`，message 点名缺口编号。
- **稿次**：未注册时正文含 `rev<revision>` 或 `drawing_hash` 前 8 位，否则 `E_DRY_RUN_OPEN`（message“不是这一稿”）。
- 真实 `dispatch/DRW-0002/dry-run.md` 与 `DRW-0001/dry-run.md` 都通过（C-02 / DRW-0001 0）。
- 解析是行级的：不识别代码围栏、嵌套表格或重复编号的语义；重复号码按最后一次处置行覆盖（测试未覆盖该极端形状）。

## 5. 条数与改动

| 项 | 值 |
|---|---|
| 修前全量（T06 收口实测） | **702 tests OK / 0 skip**（派工书 §7 写 691，是 T06 交付前的旧值；T06 review 收口为 702） |
| 修后全量 | **723 tests OK / 0 skip**（+21） |
| 本任务改动 | **10 files, +1922 行**（不含本收据）；模块 361 行、测试 246 行、六夹具 1283 行、两份夹具支撑 dry-run 32 行 |
| 新模块 | `src/codist/drawing_relations.py`（361 行，< 400） |
| 夹具 | 六份 `tests/fixtures/relations/*.md`；两份 `dispatch/DRW-{9990,9002}/dry-run.md` 为支撑 |

## 6. `scope_drift` 自审

基线 = 开工 HEAD `a59eec3`：

```powershell
$base = a59eec3470564215aff72f15b529f4f1453d0934
git worktree add F:\codist-t07-base $base
git diff $base HEAD > F:\codist-t07-base\t07.diff
cd F:\codist-t07-base
{python} -m codist.scope_drift check --diff t07.diff --drawing drawings/DRW-0002.md --task T07 --root .
```

结果：**exit 0，0 条**。T07 的模块文件、模块测试、六份 `created` 夹具与两份 `dispatch/` 支撑新文件全部在声明面内；无跨任务改动。

## 7. 风险与债务

1. **夹具支撑 dry-run 未在 `created`**：`dispatch/DRW-9990/dry-run.md` 与 `dispatch/DRW-9002/dry-run.md` 是测试支撑，不是产物；图纸已冻结，无法补声明。scope 判据放行新 `dispatch/` 文件，但评审可能要求 rev15 显式登记，或把夹具支撑改到 `--root` 下。若不允许，替代方案只有放宽“首次注册必须有 dry-run”，那会违背 AC-60，故不采用。
2. **共享 path_prefix 的 false-negative**：见 §3.3；为了不误伤 T01 的 `minimal_drawing` 而保留。若 rev15 把 `demo.cli` 接进 wiring，可收紧成严格 id。
3. **baseline @1 跳过**：`@1` 只读兼容；新规则只在 `@2` 判。若要求在 `@1` 也判，会与 `test_drawing_contract.test_baseline_kind_is_accepted` 冲突，需要改共享夹具（本任务无权）。
4. **已注册重复缺 dry-run 跳过**：DEC-08 的口径；否则 T01 的干净副本/隔离夹具会被新门禁误伤。AC-60 的“没有 dry-run”负例由未注册块证明。
5. **干跑解析是行级启发式**：无缺口段落视为零缺口；代码围栏内编号也会被枚举；重复编号按最后处置行。未在本轮覆盖这些极端形状。
6. **C-04 正例的 `drawing check`**：`baseline-with-mustnot.md` 不带 confirmation，`drawing check` 只报 `E_CONFIRMATION_MISSING`（与 baseline 无关）；`check_relations` 直喂无 `E_BASELINE_MUST_NOT`。这是为了避免测试运行把假图注册进真账本。
7. **六项检查器已齐**：`--require-checks drawings/DRW-0002.md` 现在 0；注册锁打开，后续新 revision 的注册门禁会实际生效。

T07 回执结束。
