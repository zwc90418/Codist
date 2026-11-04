# codex 只读评审 round2：B1a DRW-0011（复核 round1 的 3 条 P0）

你是同一评审者，round1 给了 `P0=3 / P1=0 / P2=0`。**只读**，不改文件、不写账本、不写 Git。
**只允许 3 条命令、5 分钟内给结论**；不要读 PRD 全文或任何 `*.rev*.json`。

## 候选与事实

- 候选：`dispatch/M3/B1a/DRW-0011.candidate.md`（round1 后 T05 的 `created` 新增了收据路径；其余未改）。
- 干跑：`dispatch/DRW-0011/dry-run.md` —— **round1 说“候选未提供”，请先用 `Test-Path dispatch/DRW-0011/dry-run.md` 核对它是否存在**；若存在，读它（约 40 行）确认缺口 1–8 都有处置。
- 派工约束：`confirmation` 明确要求“先不写，督导注册时签”。`check --stage list` 不跑 `check_confirmation`；`E_CONFIRMATION_MISSING` 只在 `--stage full` 由签名门发出，属注册步骤，不是图纸缺陷。
- `E_TRACE_WITHOUT_ARTIFACT` 的发射条件（`src/codist/drawing_artifact.py::_check_trace_without_artifact`）：**任务没有任何带 `produces` 的交付物时直接 `continue`**。T05 没有声明 `produces`，所以本码不发；实跑 `{python} -m codist.drawing check --stage list --no-strict --json dispatch/M3/B1a/DRW-0011.candidate.md --root .` 输出 `[]`（round1 后代码未改动检查器）。请核对这条判据或给出发射它的代码路径/行号。
- `E_ARTIFACT_UNPRODUCED` 只判**显式** `consumes`；T05 的三条 `consumes`（module:codist.flow_model / dispatch / note）分别由 T01/T02、T02/T03、T04 显式 `produces`，已闭合。

## 要你做的

1. 逐条复核 round1 的 3 条 P0：**成立 / 驳回 / 降级**，各 1 句理由（可引用代码路径或实跑结果）。
2. 如果驳回，不要为了凑数另找 P0；只报你在这 3 条之外**新发现**的 P0/P1（没有就写“无”）。
3. 给最终 `P0=n / P1=n / P2=n`（图纸缺陷口径；AC-10/AC-12 的环境阻塞不计入，仍单列）。

## 输出（≤ 30 行）

- 第一行 `P0=n / P1=n / P2=n`。
- `round1-P0-1: 成立/驳回 — 理由`（三条）。
- `新发现：无` 或逐条 `[P0/P1] 文件:行 问题 → 建议`。
- `## 环境阻塞项` 一节。
