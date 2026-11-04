# A6a-fix 派工：按 codex findings 修 `E_ENTRY_RELABELED` 家族判据

## 0 背景

A6a 已把 `E_ENTRY_RELABELED` 扩到“同 CLI 不同子命令”，但督导复跑的 codex 给出
**P0=0 / P1=1 / P2=3**（`dispatch/M3/A6a/codex.md`）。本轮只做修复 + 复审，不扩范围。

## 1 硬边界

- 不写 Git；不写账本；不改 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/**`。
- 只改 `src/codist/drawing_selfproof.py`、`drawing_codes.py`、`docs/DRAWING-CODES.md`、`tests/test_entry_relabel.py`，以及 `dispatch/M3/A6a-fix/**`。
- 不放宽检查；不删旧断言；不改旧测试期望来“过”。

## 2 必修

### P1（阻断）
`_cli_module_of` / `_relabel_family_index` 现在把**任何**命令的首 token 当 CLI 模块，裸命令（如 `rm -rf x`）也会进家族索引 → 可能误报。
- 只对显式 `{python} -m <module>` 建家族：`invoke` 必须 `{python}` 开头、第二 token `-m`、第三 token 是非空模块名且不在 `RUNNER_WHITELIST`。
- `_relabel_family_index` 用 `_cli_module_of(item)` 取模块，不要再用 `command_key` 的首 token 猜。
- 补测试：两条裸命令（同首 token、不同参数）不报；`{python} -m unittest ...` 不报；`{python} -m codist.plan` 与 `codist.plan_model` 不同族。

### P2（逐条处置）
1. fix 文案补 `handover.to_drawing=本图` 这条合法出路（`drawing_codes.py` + §8.16）。
2. 补 malformed 豁免负例：handover 缺/错 `to_drawing`、wiring `from` 不是 `entrypoint:<id>`、`ref` 不是字典/缺键，不能误豁免本码。
3. 报告附 9 图逐图 `audit --json` 的原始输出（或至少 findings 数组），不只汇总表。

## 3 复审

- 先跑目标测试 + 全量 `py -m unittest discover -s tests -t .`。
- 跑 9 图 `drawing audit` / `check --stage list`，确认仍 0 findings。
- 用 `dispatch/M3/A6a/codex-task-short.md` 重新跑 codex：
  `Get-Content dispatch/M3/A6a/codex-task-short.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C <仓库根> -o dispatch/M3/A6a/codex-fix.md -`
- 有 findings 继续改，直到 **P0=0 / P1=0**（P2 可带 owner/到期），把结论写 `dispatch/M3/A6a-fix/report.md`。

## 4 验收

1. 新增/修改测试通过；全量 OK。
2. `dispatch/M3/A6a/codex-fix.md` 的 P0/P1 为 0。
3. 9 图 audit/list 全 0。
4. 无 Git/账本/图纸/PRD/reqdiscuss/arch 改动。
