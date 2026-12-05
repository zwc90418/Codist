# T01 施工合同（DRW-0055 / T01 / revision 1）

本班职责：按图纸 `drawings/DRW-0055.md` 施工（**M8 修复图**，REQ-167 / AC-193），让 `codist.review run` 在**没有 `reviewers.json`** 的仓库里也能对**非 code 类型**（`prd`/`arch`/`drawing`/`milestones`）跑起来。**不是**"你的目标"，不开宿主 Goal；写完回执即回 idle。

## 0. 先读（按序）

1. `drawings/DRW-0055.md` 正文与机器块（T01 的 C-01..C-05、D-01..D-05）。**正文是判据，回执要逐条对应**。
2. `dispatch/M10/backlog-P-spec.md`（两处根因与五条验收的原始口径）。
3. `dispatch/M10/investigation-t02-prefix.md` 里"评审执行位置"的旁证（可选）。
4. 现状代码：`src/codist/review_channel.py` 的 `legacy_config_present`/`probe`/`_agents_probe_data`、`src/codist/agents_config.py` 的 `_layer`/`_groups`/`resolve`。

## 1. 要做的两处（其余不动）

**A. `agents_config.py`：`review` 段两种形状并存。**
- 平铺数组（现状）= 等价于 `{"code": [...]}`，**向后兼容必须保住**；
- 按类型分组的对象：键闭集 = `review_schema.TYPES`，值仍是 1–5 组、字段与优先级校验不变；
- `resolve()` 结果统一成 `Mapping[str, tuple[Group, ...]]`；非 code 类型**不得**继承 code 组；`defaults`/项目覆写/`max_self_review_rounds`/只读策略原样。

**B. `review_channel.py`：`probe` 的 legacy 判据改成"只有旧文件真实存在才走旧路径"。**
- 现在 `legacy = type != "code" or legacy_config_present(root)`；改成 `legacy = legacy_config_present(root)`，无旧文件时**任何类型**都走 `_agents_probe_data`；
- 缺该类型组时给**可执行 fix**（点名 `review.<type>` 与 `.codist/agents.json`），不得静默落到 code 组；
- `reuse`（`review-reuse.json` 复用声明）**仍只对 code 生效**，不要扩到非 code。

## 2. 硬约束

| 文件 | 现 | 上限 |
|---|---:|---:|
| `src/codist/review_channel.py` | 1402 | **1402（净增 0；ARCH rev56 固定锚，已批余量 0）** |
| `src/codist/agents_config.py` | 372 | 400 |

`review_channel.py` 只准**改写既有语句**，不许新增语句；装不下就 `propose` 报精确差几行。**禁写**：`prd/**`、`drawings/**`、`ledger/**`、`reviews/**`、`dispatch/**`（除 `report.md`）、`supervisor_*.py`、`channel_adapter.py`、`worker.py`、`process_tree.py`、`review.py`、`.codist/agents.json`。**不许手造 `reviewers.json`**。

## 3. 必跑证据

- C-01..C-05 的 `run.cmd`（图纸第 40–72 行）逐条 exit 0；
- `py -X utf8 -m codist.drawing check drawings/DRW-0055.md --root . --stage list` → exit 0；
- `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → 只允许原有三条棘轮红；
- 每条修法的反向判据（删哪行变红，实跑）。

## 4. 回执

`dispatch/DRW-0055/T01/report.md`（只写这个路径）。结论先行 → C-01..C-05 逐条「改哪行 / 断言 / 反证」→ 行数表 → 套件与 `drawing check` 输出 → 未动项。独立评审由督导发起；自评审若报 `os error 5` 如实记录即可。
