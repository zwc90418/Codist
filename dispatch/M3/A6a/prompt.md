# A6a 派工：`E_ENTRY_RELABELED` 扩到“同 CLI 不同子命令”

## 0 角色与目标

你是 codist 被督导派工的施工会话，**只做 A6a**（A6 的第一半；A6b 的图纸升版由督导做）。目标：把 `E_ENTRY_RELABELED` 的判据从“逐字同签名”扩到“**同 CLI 不同子命令**”（operator 2026-11-04 已选“扩”），并给出对现有 9 张图的只读影响清单。

**不要改任何 `drawings/**`**；只改代码/测试/文档 + 报告。不要写账本/Git。

## 1 环境

- 仓库根 `<仓库根>`；设 `$env:PYTHONPATH="<仓库根>\src"`。
- 必读：`src/codist/drawing_selfproof.py`（`E_ENTRY_RELABELED`/`check_entrypoint_relabels`）、`drawing.py`（`load_registered_entrypoints`、`command_key`）、`drawing_codes.py`、`docs/DRAWING-CODES.md` §8.16、`tests/test_entry_relabel.py`、`drawings/DRW-*.md`（只读）、`dispatch/M3/ROADMAP-2026-11-04.md` A6a。

## 2 硬边界

- 不写 Git；不写账本（不跑 `drawing check --stage full`、`arch register`、`closure confirm`、`--write`）。
- 不改 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/**`。
- 不放宽检查；不删旧码/fix；不改旧测试期望来“过”。
- 只改 `src/**`、`tests/**`、`docs/DRAWING-CODES.md`、`dispatch/M3/A6a/**`。

## 3 任务

### 3.1 家族判据
- 保留现有“逐字同签名”判据（`command_key` 剥可选段后全等）。
- 新增“同 CLI 不同子命令”判据：两个入口的 `{python} -m <module>` **模块根相同**（`<module>` 相同），但参数/子命令不同，也算同一家族。
- 只在以下条件同时成立时报 `E_ENTRY_RELABELED`：
  1. 入口是创建形式（不是 `ref`）；
  2. 另一张已注册图里有同家族入口；
  3. 本图**既没有声明/接收该 CLI 模块**（`architecture.modules[].path_prefix` 映射到该模块，或 handover 接收），**也没有本图 wiring**；
  4. 本条入口不是本图 `created_by` 的真实创建（按现有口径）。
- 判据要可解释：给 finding 里写清“同 CLI 家族 `<module>`，命中 `<other drawing>/<entry>`；本图未声明/未接收/无 wiring”。
- `@5`/`@6` 都跑；`audit` 与 `check` 都跑（共用 `CHECK_MODULES` 差额锁）。
- 不得把“同一张图内的不同子命令”误报；不得把“本图声明了模块”的入口误报。

### 3.2 测试与影响
- 扩展 `tests/test_entry_relabel.py`：同模块不同子命令 + created_by → 拒；ref → 过；本图声明模块 → 过；wiring → 过；不同模块 → 过；同图内不同子命令 → 过；`--help`/`--stdout` 这类形态的边界要有明确断言。
- 跑 `py -m codist.drawing check --stage list` / `audit` 对 9 张图，记录每张 findings；**只读，不改图**。把清单写进报告（哪张图/哪个入口/命中哪张已注册图/为什么）。
- 若现有 9 图有命中，**不要改图**；报告里给督导 A6b 的修复建议（加 ref / 声明模块 / wiring）。
- 全量 `py -m unittest discover -s tests -t .` OK。

### 3.3 codex review
写 `dispatch/M3/A6a/codex-task.md`，用：

```powershell
Get-Content dispatch/M3/A6a/codex-task.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C <仓库根> -o dispatch/M3/A6a/codex.md -
```

模型 `gpt-6-astra`、强度 `high`，不是 `gpt-6-astra-high`。让 codex 只读评审：家族判据是否过宽/过窄、是否误伤同图/声明模块/wiring、是否把 `--help`/`--stdout` 一刀切、9 图影响清单是否准确、测试是否假绿。有 findings 就改，重复到无 P0/P1（目标无 findings）。

### 3.4 报告
写 `dispatch/M3/A6a/report.md`：结论、判据、9 图影响清单、测试数、codex P0/P1/P2、`git status` 实际输出（不得有 drawings/prd/reqdiscuss/arch/ledger 改动）。

## 4 验收

1. 目标测试 + 全量测试 OK。
2. 9 张图 `audit` 只读结果与报告一致；没有改图。
3. `dispatch/M3/A6a/{report.md,codex.md,codex-task.md}` 齐全。
4. 无 Git/账本/`drawings/**`/`prd/**`/`reqdiscuss/**`/`arch/**` 改动。
