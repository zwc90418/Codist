# A6a-fix 报告：按 codex findings 修 `E_ENTRY_RELABELED` 家族判据

## 1 结论

- **P1 已修**：家族索引只从显式 `{python} -m <module>` 建立，裸命令（`rm -rf x`）与
  `unittest` 运行器不再进索引；`_relabel_family_index` 不再拿 `command_key` 首 token 猜。
- **P2 三条全部处置**：fix 文案补 `handover{module,to_drawing=本图}`；malformed
  `ref`/handover/wiring 负例补齐且不再误豁免；本报告 §4 附 9 图逐图 `audit --json`
  原始输出。
- **复审又发现并修掉一条 P1**：首轮复评指出 handover 豁免只比 basename，`codist.demo`
  的移交会误豁免 `other.demo`；已改成按 `path_prefix` 映射出的**完整模块名**精确匹配。
- 目标测试 **54 条 OK**；全量 **1423 条 OK**。
- 9 图 `drawing audit` 全 `findings: []` / exit 0，`check --stage list` 全 `pass` / exit 0。
- 二次 codex 复审：**P0=0 / P1=0 / P2=0**，无未处置阻断项。

## 2 P1 修复

### 2.1 首轮 codex P1：裸命令被当 CLI 模块

`src/codist/drawing_selfproof.py`：

- `_cli_module_of` 现在直接看 `invoke` 的 token：必须以 `{python}` 开头、第二个 token
  是 `-m`、第三个 token 非空且不在 `RUNNER_WHITELIST`；否则返回 `None`。
  `[...]` 可选段按声明式命令口径先剥掉。
- `_relabel_family_index` 用 `_cli_module_of(item)` 取模块名做索引键，不再用
  `command_key(...)[0]`。
- 回归测试（`tests/test_entry_relabel.py::ExplicitModuleFamilyTest`）：
  - 两条裸命令同首 token、不同参数 → 不报；
  - 对照表里的裸命令（`codist.plan ...`）不能把显式 `{python} -m codist.plan` 入口
    误报成同族；
  - `{python} -m unittest ...` 不报；
  - `codist.plan` 与 `codist.plan_model` 不同族；
  - 正例锚：显式 `{python} -m codist.plan --stdout` 与 `--check` 仍报。

### 2.2 首轮复评 P1：handover 按 basename 误豁免

`src/codist/drawing_selfproof.py`：

- 新增 `_module_name_of(prefix)`，把 `path_prefix` 统一映射成点号模块名
  （`_module_names` 与 handover 映射共用，避免两套口径）。
- 新增 `_handed_modules(block, drawing_id)`：把本图 `handover`
  （`to_drawing=本图`）里的 `module`（模块 id）经 `path_prefix` 映射成**完整模块名**；
  映射不出来（模块未声明 / 无合法 `path_prefix`）的移交不豁免。
- 判定改为 `_module_declared(module, handed_modules)`，不再用
  `module.rsplit(".", 1)[-1] in handed_in`。
- 回归测试（`HandoverModuleMappingTest`）：
  - `codist.demo` 的移交不豁免 `other.demo`；
  - `other.demo` 的移交不豁免 `codist.demo`；
  - handover 模块未声明（映射不出完整名）→ 不豁免；
  - 完整映射的正例仍豁免。
- 两条旧 handover 用例的**夹具**补了 `modules=[demo_module()]`：按
  `ownership.handover_issues`，`handover.module` 必须是本图声明的模块 id，原夹具
  是 malformed；**断言与期望未动**（仍是 `findings == []`）。

## 3 P2 逐条处置

1. **fix 文案补 handover 出路**：`src/codist/drawing_codes.py` 的
   `E_ENTRY_RELABELED.fix` 与 `docs/DRAWING-CODES.md` §8.16 码表行逐字同步，包含
   `handover{module,to_drawing=本图}`；`test_drawing_codes_have_fix` 的逐行投影仍通过。
2. **malformed 豁免负例**：`tests/test_entry_relabel.py::ExemptionShapeTest` 覆盖
   - handover 缺 `to_drawing` / `to_drawing` 指向别的图 → 不豁免；
   - wiring `from` 不是 `entrypoint:<本入口 id>`（别的入口、非入口节点）→ 不豁免；
   - `ref` 不是字典 / 缺 `drawing_id|revision|entrypoint` → 不豁免；
   - 完整 `ref` 仍是合法引用形式（正例锚）。
   实现上 `check_entrypoint_relabels` 只把 `_ref_target(entry)` 能给出完整三元组的
   入口当引用形式，形状不全的 `ref` 不再直接跳过本码。
3. **9 图逐图原始输出**：见 §4；原始日志另存
   `dispatch/M3/A6a-fix/audit-list.log`。

## 4 9 图逐图 `audit --json` / `check --stage list`

命令（每张图；不写盘）：

```
py -m codist.drawing audit <DRW-id> --root . --json
py -m codist.drawing check drawings/<DRW-id>.md --root . --stage list
```

原始输出：

```
### DRW-0001 audit --json
{
  "drawing": "DRW-0001",
  "revision": 27,
  "schema": "codist/drawing@5",
  "as_if_schema": "codist/drawing@5",
  "path": "drawings/DRW-0001.md",
  "findings": []
}
exit=0
### DRW-0001 check --stage list
pass
exit=0
### DRW-0002 audit --json
{
  "drawing": "DRW-0002",
  "revision": 24,
  "schema": "codist/drawing@5",
  "as_if_schema": "codist/drawing@5",
  "path": "drawings/DRW-0002.md",
  "findings": []
}
exit=0
### DRW-0002 check --stage list
pass
exit=0
### DRW-0003 audit --json
{
  "drawing": "DRW-0003",
  "revision": 15,
  "schema": "codist/drawing@5",
  "as_if_schema": "codist/drawing@5",
  "path": "drawings/DRW-0003.md",
  "findings": []
}
exit=0
### DRW-0003 check --stage list
pass
exit=0
### DRW-0004 audit --json
{
  "drawing": "DRW-0004",
  "revision": 5,
  "schema": "codist/drawing@5",
  "as_if_schema": "codist/drawing@5",
  "path": "drawings/DRW-0004.md",
  "findings": []
}
exit=0
### DRW-0004 check --stage list
pass
exit=0
### DRW-0005 audit --json
{
  "drawing": "DRW-0005",
  "revision": 5,
  "schema": "codist/drawing@4",
  "as_if_schema": "codist/drawing@5",
  "path": "drawings/DRW-0005.md",
  "findings": []
}
exit=0
### DRW-0005 check --stage list
pass
exit=0
### DRW-0007 audit --json
{
  "drawing": "DRW-0007",
  "revision": 3,
  "schema": "codist/drawing@5",
  "as_if_schema": "codist/drawing@5",
  "path": "drawings/DRW-0007.md",
  "findings": []
}
exit=0
### DRW-0007 check --stage list
pass
exit=0
### DRW-0008 audit --json
{
  "drawing": "DRW-0008",
  "revision": 4,
  "schema": "codist/drawing@5",
  "as_if_schema": "codist/drawing@5",
  "path": "drawings/DRW-0008.md",
  "findings": []
}
exit=0
### DRW-0008 check --stage list
pass
exit=0
### DRW-0009 audit --json
{
  "drawing": "DRW-0009",
  "revision": 2,
  "schema": "codist/drawing@4",
  "as_if_schema": "codist/drawing@5",
  "path": "drawings/DRW-0009.md",
  "findings": []
}
exit=0
### DRW-0009 check --stage list
pass
exit=0
### DRW-0010 audit --json
{
  "drawing": "DRW-0010",
  "revision": 3,
  "schema": "codist/drawing@5",
  "as_if_schema": "codist/drawing@5",
  "path": "drawings/DRW-0010.md",
  "findings": []
}
exit=0
### DRW-0010 check --stage list
pass
exit=0
```

补充核对：`load_registered_entrypoints('.', verified_events)` 返回 **31 条**创建形式
入口，全部是显式 `{python} -m ...`，`unittest` 0 条。因此本轮 P1 修复对 9 图是
**行为中性**（不会新增命中，也不会漏掉原有家族）；A6a 的 22 条“同族近失”豁免链
未变（本图声明 / 本图 wiring 仍成立）。

## 5 测试

| 范围 | 命令 | 结果 |
|---|---|---|
| 目标 | `py -m unittest tests.test_entry_relabel` | `Ran 54 tests ... OK` |
| 全量 | `py -m unittest discover -s tests -t .` | `Ran 1423 tests ... OK` |

- 新增 16 条：5 条显式模块家族、7 条 malformed 豁免、4 条 handover 完整模块名映射。
- 未删旧断言、未放宽旧检查；旧用例只调整了两处 handover 夹具的模块声明（§2.2），
  期望未动。
- 全量日志：`dispatch/M3/A6a-fix/fullsuite.log`。

## 6 codex 复审

命令（与派工 §3 一致）：

```
Get-Content dispatch/M3/A6a/codex-task-short.md -Raw -Encoding UTF8 |
  codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C <仓库根> `
  -o dispatch/M3/A6a/codex-fix.md -
```

- **首轮复评**（修复丢到 `dispatch/M3/A6a-fix/codex-round1.md`）：
  `P0=0 / P1=1 / P2=0`，唯一 P1 是 §2.2 的 handover basename 误豁免。
- **二次复评**（`dispatch/M3/A6a/codex-fix.md`，最终结论）：
  `P0=0 / P1=0 / P2=0`；四条回答均“无需修改”，末行“未发现未处置 P0/P1”。

最终复审原文：

```
P0=0 / P1=0 / P2=0

1. `[P0/P1/P2] src/codist/drawing_selfproof.py:1117-1150,1125-1142,1235-1244` 家族键严格要求显式 `{python} -m` 且模块名精确相同，并排除同图入口；未发现 P0/P1 级过宽、过窄或绕过 → 无需修改。

2. `[P0/P1/P2] src/codist/drawing_selfproof.py:557-567,1153-1172,1222-1234；docs/DRAWING-CODES.md:173` 五类豁免均有精确匹配，malformed `ref`、handover、wiring 的反例测试也覆盖 → 无需修改。

3. `[P0/P1/P2] tests/test_entry_relabel.py:327-376,486-581；dispatch/M3/A6a/report.md:99-107` 仅有一处旧期望随 A6a 契约扩展改为“应报”，断言仍严格；未见删断言或放宽检查造成假绿 → 保留并注明这是契约变更。

4. `[P0/P1/P2] dispatch/M3/A6a/report.md:42-90；tests/test_entry_relabel.py:327-377` 九图清单、22 条豁免近失及 `--help`/`--stdout`/`--write` 边界均有对应证据；DRW-0005/0009 的 `@4` 按 `@5` 体检已明确标注 → 结论可信，无需修改。

未发现未处置 P0/P1
```

## 7 变更面与边界

改动文件（全部在派工允许范围内）：

- `src/codist/drawing_selfproof.py`：显式模块家族索引、handover 完整模块名映射、
  完整 `ref` 形状门、相关 docstring。
- `src/codist/drawing_codes.py`：`E_ENTRY_RELABELED` fix 文案。
- `docs/DRAWING-CODES.md`：§8.16 段与码表行、malformed 豁免口径。
- `tests/test_entry_relabel.py`：新增 16 条用例；两处 handover 夹具补模块声明。
- `dispatch/M3/A6a-fix/**`：本报告、原始日志、首轮 codex 输出。
- `dispatch/M3/A6a/codex-fix.md`：按派工 §3 指定的复审输出文件（唯一动到的
  `A6a/` 文件）。

没有改 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/**`、账本；没有写 Git；
没有跑 `drawing check --stage full` / `arch register` / `closure confirm` / 任何
`--write`；没有重新注册任何图纸。

`git status --short` 实际输出：

```
 M docs/DRAWING-CODES.md
 M src/codist/drawing_codes.py
 M src/codist/drawing_selfproof.py
 M tests/test_entry_relabel.py
?? dispatch/M3/A6a-fix/
?? dispatch/M3/A6a/
```

（`dispatch/M3/A6a/` 是上一轮 A6a 的未跟踪派工记录；本轮只新增
`codex-fix.md`。）
