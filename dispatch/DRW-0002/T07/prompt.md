# 派工：DRW-0002 / T07「关系层与干跑门禁」

> 你是施工 worker。工作区 `F:\codist`（Windows，PowerShell 7）。只做这一件事：按已注册合同完成 **T07**，逐条交回收据。
> 合同：`drawings/DRW-0002.md` **rev14**（`drawing_hash = 953991a67afbe233a59d71fc13601a82f07255663434110d73bc982c7fba8c12`，账本 seq 60），钉 PRD-0001 **rev11**。
> 前置：T01–T06 全部复核通过（**702 tests OK / 0 skip**，派工时 HEAD = `3ba7662`；T06 收口见 `dispatch/DRW-0002/T06/review.md`）。必读 `dispatch/DRW-0002/T05/review.md` §6 与 `dispatch/DRW-0002/T06/receipt.md` §R6（判定器口径与自审惯例）。
> 这一轮之后**六项检查器就齐了**（`drawing_relations` 是最后缺的一项）：`--require-checks` 从红转绿，注册锁打开。所以 C-02 不只是本任务的判据，也是整条链的门槛——本图必须在新规则下仍然 `pass`。

## 0. 环境

- Python：`E:\python\python.exe`（3.12.9）；`PYTHONPATH=F:\codist\src`；`PYTHONIOENCODING=utf-8`。
- 只本地提交、**永不 push**；小步提交（信息带 C 编号）。不重启 DSH、不建会话、不联网。
- **自审基线 = 开工时 `git rev-parse HEAD`**（自己记，写进收据）。

## 1. 你在造什么

| id | 交付物 | 关键要求 |
|---|---|---|
| D-01 | `src/codist/drawing_relations.py` | 导出 **`check_relations(block, findings, root=".")`**（`drawing.py` 的 `CHECK_MODULES` 已经登记了 `drawing_relations#check_relations`，签名必须是 `(block, findings, root)`）；三条关系判定 + 干跑门禁 + baseline 约束，见 §5 |
| D-02 | 干跑门禁（同一个模块内） | 新 revision 首次注册必须有 `dispatch/<drawing_id>/dry-run.md` 且缺口逐条处置；已注册版本重复校验不重判"是不是这一稿"，但仍判缺口处置（DEC-08）；**`dry-run.md` 不是本任务产物** |
| D-03 | `baseline` 任务的额外约束 | `must_not` 必须含「不得改实现」（`E_BASELINE_MUST_NOT`）；交付物不许出现 `kind: "command"` |
| D-04 | `tests/test_drawing_relations.py` + **六份夹具** | `tests/fixtures/relations/{step-uses-later-entrypoint,entrypoint-created-twice,module-unreachable,baseline-without-mustnot,baseline-with-mustnot,milestone-not-ready}.md` |

## 2. 步骤（C 表按合同原文，命令不要改）

| C | 命令 | 期望 |
|---|---|---|
| C-01 | `{python} -m unittest tests.test_drawing_relations` | 0 |
| C-02 | `{python} -m codist.drawing check drawings/DRW-0002.md` | 0 |
| C-03 | `{python} -m codist.drawing check tests/fixtures/relations/step-uses-later-entrypoint.md` | 2，首行 `E_STEP_USES_LATER_ENTRYPOINT` |
| C-04 | `{python} -m codist.drawing check tests/fixtures/relations/baseline-without-mustnot.md` | 2，首行 `E_BASELINE_MUST_NOT` |
| C-05 | `{python} -m codist.drawing check tests/fixtures/relations/milestone-not-ready.md` | 2，首行 `E_MILESTONE_NOT_READY` |
| C-06 | `{python} -m unittest tests.test_drawing_contract` | 0 |

## 3. 写权限

- `authority_of` → `drawing_relations#check_relations`：新建 `src/codist/drawing_relations.py`。
- `created` → §1 的六份夹具 + `tests/test_drawing_relations.py`（`tests/test_<模块>*.py` 由模块声明派生，不用额外声明）。
- **禁止**：`drawings/**`、`prd/**`、`ledger/**`、`reqdiscuss/**`、`dispatch/DRW-0002/dry-run.md`、`src/codist/drawing.py`、`drawing_schema.py`、`drawing_checks.py`、`drawing_codes.py`、`prd_revision.py`、`ownership.py`、`declarations.py`、`checklist.py`、`decision.py`、`docs/**`、共享夹具 `tests/support.py` 与 `tests/drawing_support.py`、别的任务的模块与测试。
- 合同缺口 → 写 `dispatch/DRW-0002/T07/proposal-<n>.md`（gap / options / 影响 / 建议）并**停下等裁**。

## 4. 六条硬约束

1. **只看块，不看 cwd**：`root` 参数是唯一根；不得依赖进程 cwd（`root` 可能是临时目录）。
2. **不重判历史**：已注册版本（`drawings/REGISTRY.json` 或账本里有同 `(drawing_id, revision, hash)`）不判"干跑是不是这一稿"、不判时间戳；只判缺口处置。
3. **本图与 DRW-0001 都不许被自判红**：新规则上线后 `codist.drawing check drawings/DRW-0001.md` 与 `drawings/DRW-0002.md` 都必须还是 `pass/0`。先用只读脚本在真块上算一遍再动手。
4. **不实现 REQ-58**：不做双属主 / 跨图穿越 / `resolution_by`；混进来会让本图 EP-01 自判红。
5. **不改 `created_by` 语义**：它仍是"创建者任务 id"。
6. **夹具是被规则判的对象，不是规则的形状**：C-03/C-04/C-05 只准改夹具让它撞上对应码，**禁止**放宽判据去让夹具过；反过来也不准为了让 C-02 绿而给真图开白名单。

## 5. 判定口径（钉死，别自创）

### 5.1 命令归一化

- 去掉 `{python}` 前缀与 `-m`；把 `[ ... ]` 可选段整段删掉再切词。
- **入口签名** = `模块名` + 其后第一个非选项 token（子命令）。例：`{python} -m codist.drawing check drawings/DRW-0002.md [--stage list]` → `('codist.drawing','check')`；`{python} -m codist.doctor [--json]` → `('codist.doctor',)`。
- 步骤命中入口：`steps[].run.cmd` 的签名与入口签名**相等**。

### 5.2 三条关系判定

| 码 | 判据 |
|---|---|
| `E_STEP_USES_LATER_ENTRYPOINT` | 某任务步骤命中的入口，其 `created_by` 不在该任务的**依赖闭包**里。闭包 = `depends_on` 传递闭包 + `prerequisite` 里 `task_accepted(T<n>)` 的传递闭包。message 必须点名入口 id 与创建者任务。 |
| `E_ENTRY_CREATED_TWICE` | 同一个 `entrypoints[].id` 出现两个不同的 `created_by`。 |
| `E_MODULE_UNREACHABLE` | `architecture.modules[]` 里某个 `id` 不出现在任何 `wiring[].from` / `wiring[].to` 的 **`module#attr` 左半**里。 |

### 5.3 干跑门禁

- 文件位置：`<root>/dispatch/<drawing_id>/dry-run.md`。不存在 → `E_DRY_RUN_MISSING`。
- **缺口枚举**：任一标题行（`#` 开头）含「缺口」或 `gap`（不分大小写）的段落里，`^\s*(\d+)[.、)]\s+\S` 的行就是一条缺口；编号取该数字。
- **处置表**：Markdown 表格，表头里有一格含「处置」或等于 `disposition`（不分大小写）；该列即处置列。第一格是缺口编号的行提供处置文本。
- 某条缺口没有对应行、处置列空、或处置文本含 `未处置` / `待定` / `TODO` / `open` → `E_DRY_RUN_OPEN`，并点名缺口编号。
- **首次注册**（本 rev 在 registry **与** 账本里都没有同 hash 记录）额外要求：文件正文含 `rev<revision>` 或本稿 `drawing_hash` 前 8 位，否则 `E_DRY_RUN_OPEN`（message 写"不是这一稿"）。
- 已注册版本的重复校验：跳过上一条，其余照判。

### 5.4 baseline 约束

- `kind == "baseline"` 的任务：`must_not` 任一元素含「不得改实现」子串 → 通过；否则 `E_BASELINE_MUST_NOT`（点名 task_id）。
- 同一任务 `deliverables[].kind` 出现 `command` → 也报 `E_BASELINE_MUST_NOT`（message 说明"交付物不许是可执行命令类"）。
- 仓库里现在**没有** baseline 任务（两张图都是 build/integration），所以这条规则只能由夹具与单测证明。

### 5.5 夹具必须能独立被 `drawing check` 判

C-03/C-04/C-05 用的是**默认 root（仓库根）**，所以这三份夹具要过结构、id、版本与前三项检查器（`declarations` / `checklist` / `decision`），然后才撞上目标码。做法：

- 以 `tests/fixtures/prd-revision/early/drawings/DRW-9998.md` 为模板（既有可用的最小图），换 `drawing_id`（建议 `DRW-9990` 起）、`revision`（选一个 registry/账本里不存在的）、重算 `confirmation.drawing_hash` 与 `capability_ref`；
- C-05 的夹具用真里程碑：`milestone: "M2"`（`docs/plan.milestones.json` 里 M2 的 `after=["M1"]`，M1 未收口 → `E_MILESTONE_NOT_READY`）；**不要**自己造 plan；
- 装配顺序：先让命令跑到"只剩一个目标码"，再核对首行。

## 6. 自审配方（写进收据）

```powershell
$base = git rev-parse HEAD          # 开工先记
git worktree add F:\codist-t07-base $base
git diff $base HEAD > F:\codist-t07-base\t07.diff
cd F:\codist-t07-base
{python} -m codist.scope_drift check --diff t07.diff --drawing drawings/DRW-0002.md --task T07 --root .
git worktree remove F:\codist-t07-base --force
```

期望 0 条；只来自督导并发提交的条目点名分开列；越界先停下报告。

## 7. 测试要求（`tests/test_drawing_relations.py`）

- 三条关系：各一条命中 + 至少一条不命中（例如 created_by 在闭包内 → 不报；模块被 `entrypoint:` 端点"触达"但仍无 `module#attr` → 仍报，写清这是口径）；
- 干跑：缺失 / 未处置 / 处置齐全 / 「不是这一稿」/ 已注册版本跳过"这一稿"但保留缺口处置，各一条（前两类在临时 root 里造，不新增仓库夹具）；
- baseline：缺 must_not → 拒；有 must_not → 放行；`deliverables` 含 `command` → 拒；`baseline-with-mustnot.md` 用 `drawing check` 跑出 0 或只报与 baseline 无关的码（若报别的码，说明模板没装配好，回去改夹具）；
- 六个夹具各被 `check_relations` 直接喂块跑一次（不依赖 `drawing check` 的落盘）；
- 全量：`{python} -m unittest discover -s tests -t .`，报修前（691）/修后条数。

## 8. 收据

`dispatch/DRW-0002/T07/receipt.md`：结论、C-01…C-06 表（命令/退出码/首行）、修前修后条数、改动文件与行数、**三条关系的口径复述与已知边界**（false-positive / false-negative 各写清）、干跑解析规则的边界（比如没有缺口段落时怎么判）、`scope_drift` 自审、风险与债务、最后一行 `T07 回执结束。`

## 9. 不许做

- 不交付 `dispatch/DRW-0002/dry-run.md`，不重写它，不把它算成产物。
- 不改码表、不新增错误码（`E_STEP_USES_LATER_ENTRYPOINT` / `E_ENTRY_CREATED_TWICE` / `E_MODULE_UNREACHABLE` / `E_DRY_RUN_MISSING` / `E_DRY_RUN_OPEN` / `E_BASELINE_MUST_NOT` 都已在码表）。
- 不做 T08–T10。
- 不为让规则变绿去改真图/真干跑记录。

## 10. 停下来的条件

需要新错误码；需要改 `drawings/**`、PRD、码表；需要放宽 `drawing.py` 的检查顺序或 `CHECK_MODULES`；夹具无论如何装配都会先撞上别的码（说明口径与 `checklist`/`decision` 冲突 → 写 proposal 停下）。
