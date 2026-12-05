# A6a 报告：`E_ENTRY_RELABELED` 扩到“同 CLI 不同子命令”

## 1 结论

- **判据已扩**：从“逐字同签名”扩到“**同 CLI 家族**”（`{python} -m <module>` 的模块根相同；子命令/参数可以不同），老判据作为家族的特例保留；原有豁免（`ref`、本图声明模块、handover 接收、本图 wiring）全部保留并收紧到“形状完整才算证据”。
- **9 张已注册图零命中**：`drawing audit` 与 `drawing check --stage list` 对 9 图逐张 exit 0、`findings` 均为 0；**没有改任何图**。
- **22 条“同族近失”全部落在豁免上**（声明模块 / 接收 handover / wiring），说明扩后的判据是活的；其中 `DRW-0004/EP-05` 只靠“声明模块”豁免，是最接近命中的一条。
- **评审**：两份只读 codex 评审，均 P0=0；同一处 P1（裸命令的首 token 被当 CLI 模块）已在同一工作树由后续 A6a-fix 轮修复（显式 `{python} -m` 门 + 回归测试）。A6a-fix 轮正在做独立复审，结论以该轮产出的 `dispatch/M3/A6a-fix/codex-fix.md` 为准（写作时尚未落盘）。详见 §5。
- 目标测试 50 条 OK；全量 1419 条 OK（§4）。本会话没有写 Git/账本，没有改 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/**`。

## 2 判据（`src/codist/drawing_selfproof.py`）

`check_entrypoint_relabels` 只在下面四条**同时**成立时报 `E_ENTRY_RELABELED`：

1. 入口是**创建形式**：不是形状完整的 `ref`（形状不全的 `ref` 由结构层报，不能拿来豁免本码）；
2. **另一张已注册图**里有**同家族**入口：`{python} -m <module>` 的 `<module>` 相同。逐字同签名（`command_key` 剥 `[...]` 可选段后全等）是家族的特例；同模块的**不同子命令/旗标**（`check` vs `--help`、`check` vs `--stdout`、`--write` vs `--check`）同样算命中；
3. 本图**既没有声明/接收该 CLI 模块**（`architecture.modules[].path_prefix` 映射到该模块或其子模块，或 `handover{module,to_drawing=本图}` 接收），**也没有本图 wiring**；
4. 本条入口**不是本图 `created_by` 的真实创建**：沿用现有口径，由第 3 条证明（无声明、未接收、无承载）；`created_by` 本身是否真实任务由 `E_ENTRY_CREATOR_UNKNOWN` 单独报，不重复判。

实现要点：

- **家族键只从显式 `{python} -m <module>` 来**（`_cli_module_of` 检查 `invoke` 的 `{python}` / `-m` / 非空模块名 / 非 `unittest` 运行器）。不拿任意命令的首 token 当模块，避免 `rm -rf dist` 这类裸命令被误归入家族（A6a-fix P1）。
- 家族索引（`_relabel_family_index`）键是模块根，值里保留 `command_key` 以区分“逐字同签名 / 子命令不同”，finding 分别写清；同一索引不会再把同模块不同参数放过。
- 声明口径复用 `_module_names`（`path_prefix` 的目录/单文件映射，与 `E_STEP_CMD_UNRESOLVED` 同一套），**不按 `modules[].id` 匹配**：`id` 与 `path_prefix` 的对应没有机器门，拿 `id` 当声明会放过“声明了 id 但路径不是自己的”入口。声明 `codist.demo` 同时覆盖 `codist.demo.cli`。
- 同一张图内的不同子命令不误报：`load_registered_entrypoints` 用 `exclude_drawing_id` 排除本图，判据里再按 `drawing_id` 过滤一次。
- 孪生入口按 `(drawing_id, revision, entrypoint, invoke)` 排序，优先“逐字同签名”的孪生；finding 固定包含“同 CLI 家族 `<module>`、命中 `<图>/<入口>`、本图未声明/未接收/无 wiring、逐字同签名还是子命令不同”（R22 确定性，不靠登记顺序）。
- `@5`/`@6` 都判；`check`（`validate_machine`）与 `audit`（`audit_block`）都经 `run_checks` 调到同一个函数，差额锁 `tests/test_drawing_audit.py::test_excluded_checkers_are_only_the_registration_gates` 未动。
- 码表 fix 与 `docs/DRAWING-CODES.md` §8.16 已同步（含 `ref`、声明模块、handover 接收、wiring、改步骤五条出路），逐行投影测试 `test_drawing_codes_have_fix` 锁住。

## 3 9 图影响清单（只读实测）

命令（每张图都跑，`--root .`，不写盘）：

```
py -m codist.drawing audit <DRW-id> --root .
py -m codist.drawing check --stage list drawings/<DRW-id>.md --root .
```

逐图 `audit --json` 的 `(drawing, revision, findings 条数)`（原始 findings 数组均为 `[]`）：

```
DRW-0001 rev27 as_if=codist/drawing@5 findings=[]
DRW-0002 rev24 as_if=codist/drawing@5 findings=[]
DRW-0003 rev15 as_if=codist/drawing@5 findings=[]
DRW-0004 rev5  as_if=codist/drawing@5 findings=[]
DRW-0005 rev5  as_if=codist/drawing@5 findings=[]
DRW-0007 rev3  as_if=codist/drawing@5 findings=[]
DRW-0008 rev4  as_if=codist/drawing@5 findings=[]
DRW-0009 rev2  as_if=codist/drawing@5 findings=[]
DRW-0010 rev3  as_if=codist/drawing@5 findings=[]
```

| 图 | revision | schema | audit | check --stage list |
|---|---|---|---|---|
| DRW-0001 | rev27 | `@5` | 0 findings / exit 0 | pass / exit 0 |
| DRW-0002 | rev24 | `@5` | 0 findings / exit 0 | pass / exit 0 |
| DRW-0003 | rev15 | `@5` | 0 findings / exit 0 | pass / exit 0 |
| DRW-0004 | rev5 | `@5` | 0 findings / exit 0 | pass / exit 0 |
| DRW-0005 | rev5 | `@4`（按 `@5` 体检） | 0 findings / exit 0 | pass / exit 0 |
| DRW-0007 | rev3 | `@5` | 0 findings / exit 0 | pass / exit 0 |
| DRW-0008 | rev4 | `@5` | 0 findings / exit 0 | pass / exit 0 |
| DRW-0009 | rev2 | `@4`（按 `@5` 体检） | 0 findings / exit 0 | pass / exit 0 |
| DRW-0010 | rev3 | `@5` | 0 findings / exit 0 | pass / exit 0 |

**没有任何新增 `E_ENTRY_RELABELED`**。为证明扩后的判据不是“永远不报”，把 9 图当前 31 条创建形式入口与彼此的当前登记版本做同模块交叉比对：**22 条同族近失，全部因豁免成立而不报**：

| 图/入口 | 模块 | 命中（另一张图） | 豁免 |
|---|---|---|---|
| DRW-0001 EP-01/02/03 | `codist.ledger` | DRW-0002 rev24 EP-06 | declared + wired |
| DRW-0001 EP-04 | `codist.plan` | DRW-0004 rev5 EP-04（`--check` vs `--stdout`） | declared + wired |
| DRW-0001 EP-05 | `codist.scope_drift` | DRW-0002 rev24 EP-07 | declared + wired |
| DRW-0001 EP-07 | `codist.prd` | DRW-0002 rev24 EP-08、DRW-0004 rev5 EP-02 | declared + wired |
| DRW-0001 EP-08 | `codist.drawing` | DRW-0002 rev24 EP-01、DRW-0004 rev5 EP-01/06/07 | declared + wired |
| DRW-0001 EP-09 | `codist.milestones` | DRW-0004 rev5 EP-03/EP-05 | declared + wired |
| DRW-0002 EP-01 | `codist.drawing` | DRW-0001 rev27 EP-08、DRW-0004 rev5 EP-01/06/07 | declared + handed + wired |
| DRW-0002 EP-06 | `codist.ledger` | DRW-0001 rev27 EP-01/02/03 | declared + handed + wired |
| DRW-0002 EP-07 | `codist.scope_drift` | DRW-0001 rev27 EP-05 | declared + handed + wired |
| DRW-0002 EP-08 | `codist.prd` | DRW-0001 rev27 EP-07、DRW-0004 rev5 EP-02 | declared + handed + wired |
| DRW-0003 EP-01/02 | `codist.closure` | DRW-0005 rev5 EP-01（`--help` 形态） | declared + wired |
| DRW-0004 EP-01 | `codist.drawing` | DRW-0001 rev27 EP-08、DRW-0002 rev24 EP-01 | declared + wired |
| DRW-0004 EP-02 | `codist.prd` | DRW-0001 rev27 EP-07、DRW-0002 rev24 EP-08 | declared + wired |
| DRW-0004 EP-03 | `codist.milestones` | DRW-0001 rev27 EP-09 | declared + wired |
| DRW-0004 EP-04 | `codist.plan` | DRW-0001 rev27 EP-04 | declared + wired |
| **DRW-0004 EP-05** | `codist.milestones` | DRW-0001 rev27 EP-09（`check` vs `check docs/...`） | **仅 declared**（无 wiring） |
| DRW-0004 EP-06/07 | `codist.drawing` | DRW-0001 rev27 EP-08、DRW-0002 rev24 EP-01 | declared + wired |
| DRW-0005 EP-01 | `codist.closure` | DRW-0003 rev15 EP-01/02（`--help` vs `check/confirm`） | declared + wired |

两点值得注意（也是扩判据真正生效的地方）：

1. **`DRW-0004/EP-05`**：`codist.milestones check` 与 `DRW-0001/EP-09` 的 `codist.milestones check docs/MILESTONES.draft.md` 是**同模块不同参数**——旧判据完全不看，新判据会命中；它只靠“本图声明了 `milestones` 模块”豁免，说明豁免链是必要的、不是摆设。
2. **`DRW-0005/EP-01`**：`codist.closure --help` 与 `DRW-0003` 的 `closure check/confirm` 同模块不同子命令；按“扩”它属于家族，但本图声明了 `closure` 且有 wiring，所以不报。`--help` 不再被当成天然豁免形态，只有声明/接收/wiring 才能豁免。

**对 A6b 的修复建议：无。** 9 图没有命中，不需要加 `ref`、补模块声明或补 wiring；A6b 只需做原来的三图升版（rev28/25/16 → `@6` + ARCH pin + T03/expected）。若督导想降低未来风险，可把 `DRW-0004/EP-05` 的“仅靠声明豁免”记一条说明（不必须）。

## 4 测试

`tests/test_entry_relabel.py`（**50 条**，全部通过）：

- 反例：同签名 + `created_by` 被拒；**同模块不同子命令**被拒（`@5` 与 `@6` 各一条）；`--help`、`--stdout` 形态被拒；`--write` vs `--check`（旧口径留给评审的形态）现在被拒。
- 正例：`ref`、本图声明模块（单文件 `path_prefix`、目录 `path_prefix` 下的子模块）、handover 接收、本图 wiring、不同模块根（`codist.demo` vs `codist.demo_extra`、`codist.plan` vs `codist.plan_model`）、**同图内不同子命令**、没有登记表时不猜。
- 形态边界：裸命令（`rm -rf build` vs `rm -rf dist`）不进家族；`{python} -m unittest ...` 不进家族；显式 `{python} -m` 同模块不同子命令仍报（修复没有把合法家族一起关掉）。
- 豁免形状：handover 缺/错 `to_drawing`、wiring `from` 不是本入口、`ref` 不是字典/缺键都不能误豁免；形状完整的 `ref` 仍豁免。
- 文案：逐字同签名与“子命令/参数不同”分别写清；finding 含模块、命中图/入口、“未声明/未接收”“wiring”。
- 路径：`run_checks`（`check` 与 `audit` 共用）里确实报出同一条码，避免“只在单测里成立”。
- 旧用例只改了一条：`test_different_signature_is_not_this_defect` → `test_different_subcommand_is_now_the_same_family`（旧期望与 operator 的“扩”直接冲突，按新契约改成反例；不是为过测试而放宽）。其余旧断言原样保留。

全量：`py -m unittest discover -s tests -t .` → `Ran 1419 tests ... OK`（exit 0）。基线 1391；A6a 新增 16 条 → 1407；A6a-fix 轮再补 12 条 → 1419。

## 5 codex 评审（两份，均已保存）

| 评审 | 简报 | 结论 | 记录 |
|---|---|---|---|
| 督导短简报 | `codex-task-short.md` | **P0=0 / P1=1 / P2=3** | `codex-supervisor.md`（`codex-run.log` 摘录） |
| 本会话长简报 | `codex-task.md` | **P0=0 / P1=2 / P2=2** | `codex.md` |

两份评审的 P1 指向同一处代码缺陷，另有一条不同：

- **P1（真实，已修）**：`_cli_module_of` / `_relabel_family_index` 未要求命令确实以 `{python} -m` 开头，裸命令会按首 token 归入 CLI 家族。A6a-fix 轮已改为“显式 `{python} -m <module>` 才建家族”，并补 `ExplicitModuleFamilyTest` 5 条（裸命令两条、裸命令对照、`unittest` 运行器、`plan` vs `plan_model`、显式家族仍报）。当前树 50 条目标测试通过。
- **P1（长简报另有，非代码缺陷）**：`dispatch/M3/A6a-fix/` 未跟踪目录被当成越界变更。该目录是督导在 05:00 并发派发的 A6a-fix 轮（`dispatch.md` 记 DSH session `session-af688646…`），不是本会话创建，也不在本会话可改范围；本会话未删除、未修改它。
- **P2（短简报 1）**：fix 文案漏写 handover 出路 → 已在 `drawing_codes.py` 与 §8.16 补 `handover{module,to_drawing=本图}`。
- **P2（短简报 2）**：malformed 豁免缺负例 → 已补 `ExemptionShapeTest` 7 条（handover 缺/错 `to_drawing`、wiring 非本入口、非字典 `ref`、缺键 `ref`、完整 `ref` 仍豁免）。
- **P2（短简报 3）**：报告只有汇总、没有可复核原始输出 → 本报告 §3 已补逐图 `audit --json` 的 findings 数组与命令。
- **P2（长简报 2，报告与评审数字不一致）**：本报告已按两份评审的实际数字重写。

**收口状态**：P0=0；唯一的代码 P1 已在树内修复并有回归测试。对该修复的独立复审由 A6a-fix 轮产出 `dispatch/M3/A6a-fix/codex-fix.md`（写作时该轮仍在跑，最终 P0/P1 以它为准）。本会话的 A6a 评审记录以 `codex.md` / `codex-supervisor.md` 两份并存为准，避免单份覆盖。

## 6 变更面与边界

改动文件（全部在允许范围内；这 4 个文件在 A6a 之后又被并发 A6a-fix 轮继续修改，最终树以当前内容为准）：

- `src/codist/drawing_selfproof.py`：家族索引 + 四条判据 + 显式 `{python} -m` 门 + 确定性孪生选择 + 可解释文案（A6a-fix 补 P1 门与 malformed 形状判据）。
- `src/codist/drawing_codes.py`：`E_ENTRY_RELABELED` 的 fix 文案（ref / 声明模块 / handover 接收 / wiring / 改步骤五条出路）。
- `docs/DRAWING-CODES.md`：§8.16 段与码表行。
- `tests/test_entry_relabel.py`：新增 28 条用例（A6a 16 + A6a-fix 12）、改写 1 条与新契约冲突的旧用例。
- `dispatch/M3/A6a/{report.md,codex.md,codex-task.md,codex-supervisor.md}`：本轮记录。
- `dispatch/M3/A6a-fix/**`：督导并发派发的修复轮记录（不在本会话范围内）。

没有改 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/**`、账本；没有跑 `drawing check --stage full` / `arch register` / `closure confirm` / 任何 `--write`；没有写 Git。

`git status --short` 实际输出：

```
 M docs/DRAWING-CODES.md
 M src/codist/drawing_codes.py
 M src/codist/drawing_selfproof.py
 M tests/test_entry_relabel.py
?? dispatch/M3/A6a-fix/
?? dispatch/M3/A6a/
```
