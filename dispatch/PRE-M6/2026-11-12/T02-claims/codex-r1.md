## 结论

不可接受：数据改动与计数基本一致，但旧回填的 `digest` 守卫挡不住续行正文变化，且 REQ-106 的 heading 认领不足以单独陈述该 REQ。

## 发现

### P0

- 无。

### P1

- `dispatch/PRE-M6/2026-11-12/T02-claims/refresh.py:291` — 旧回填只校验首行 `digest`。续行或整节正文变化而首行不变时，脚本仍会刷新 `full_digest`/`section_digest`，可能在无人重判时让 strict 变绿。建议旧条目缺少 `text`、`full_digest` 或 `section_digest` 时直接要求人工确认，或用完整基线正文校验。

- `dispatch/PRE-M6/2026-11-12/T02-claims/req-claims.md:8-12` — REQ-106 认领的是“新 M5 的范围” heading；`claims init` 只出现在同节正文第 5 项，heading 本身没有陈述增量合并、幂等和 `--reset` 判据。`body_digest` 能绑定整节，但不能把 heading 变成真正的一一对应 clause。建议补一条明确陈述 REQ-106 的需求 clause，或将该 REQ 留入 proposal。

### P2

- `dispatch/PRE-M6/2026-11-12/T02-claims/refresh.py:250-258` — baseline 读取失败、集合不一致或 JSON 异常时统一退回当前文件；这会把“无法证明改动前状态”变成 0 差异，存在漏报风险。建议 `HEAD`/显式 baseline 读取失败时失败关闭。

- `dispatch/PRE-M6/2026-11-12/T02-claims/reread.md:41-44`、`:80-83` — `ac-contract#04#c01`（旧写法冲突复盘）和 `audit-gaps#05#c01`（现状诊断）仍判为 `prd`，理由是“同锚点整体认领”。它们本身更像复盘/背景；本轮没有 verdict 变化，因此未破坏本次 strict，但应按 clause 单独重判。

### P3

- 无。

## 四问逐条回答

1. `judgments.tsv:2-3` 的两条删除有正文依据。`review-reqs#09#c01/#c02` 是常量唯一权威候选，PRD 的 REQ-122 source_ref 实际指向 `#11`，因此删除误指 target 正确。没有新增硬指 target。17 条中 REQ-106 的 heading 证据不足，见 P1。

2. 本次没有 verdict 变化，未发现把新需求降为 `out_of_scope`。`#09` 原本就是 out_of_scope，只删除非法 target。仍有少数复盘/现状条款留在 `prd`，见 P2；当前 REQ 覆盖仍由同锚点的规范性条款承担。

3. `--check` 的控制流在写盘前返回，确实不写 `claims.json`；本地哈希核对也未变化。脚本不会自动改 verdict，只会在 out_of_scope 且确认不属于任何 `source_refs` 时删除 target。`--emit` 默认以 `HEAD` 为 baseline，重复执行会稳定报告相同的历史差异；但 baseline 失败回退当前文件，存在漏报风险。旧回填 digest 守卫本身不完整，见 P1。当前环境 `py` 无可用解释器，未重新执行 Python 命令。

4. 16 条认领 clause 与对应 REQ 基本直接对应，17 个 picked clause 没有重复使用。REQ-106 是例外：真正的需求只在整节正文中出现，所选 heading 本身不够具体。

## 计数

P0: 0 / P1: 2 / P2: 2 / P3: 0

收据数字与静态数据一致：当前 `claims.json` 为 `prd=836`、`out_of_scope=467`，无 verdict 变化；diff 含 48 个 `full_digest`、48 个 `section_digest`、8 个 `body_digest` 补齐，以及 2 个 target 删除；`judgments.tsv` 有 2 条数据行。`171→0` 的运行结果因本环境无 Python 未能独立复跑。