# 独立复审任务：PRD-0001 rev40（rev39 的修复版）

你是本仓**独立评审者**（只读）。不改文件、不跑测试、不写 Git。

## 背景

rev39 被上一轮评审判 `fail`（P0=5 / P1=16 / P2=1），原文在 `dispatch/M9/REVIEW-PRD39/astra-r1.md`，
督导裁定与改法在 `dispatch/M9/REVIEW-PRD39/VERDICT.md`。本轮对象是**修复版 rev40**。

## 评审对象

- `prd/PRD-0001.md`：`revision` 39 → **40**。
- 上一版快照：`prd/PRD-0001.rev39.json`（`machine` 键下是 rev39 的完整机器块，可直接对比）。
- 本版只应改动 **REQ-172…REQ-181** 与 **AC-198…AC-207**（外加 `revision` 与版本记录行）；
  前 171 条 REQ 与 197 条 AC 及其余顶层字段应与 rev39 逐项相同。

## 要看什么

1. **上一轮 22 条 findings 是否真的修好**：按 `astra-r1.md` 的 `path` 逐条核对 rev40 的对应位置；
   对每条给出 `fixed / partially-fixed / not-fixed` 与一句证据（引用 rev40 的哪句话）。
2. **有没有引入新冲突**：改后的 10 条 REQ / 10 条 AC 是否与 `REQ-08/11/12/13/38/39/72/140/141/142/149/160/162/163/164/169` 冲突。
3. **`criterion` 与 `cases` 是否一一对应**（cN 与 case id 集合相同）。
4. **零改动是否成立**（除上述 10+10 外无改动）。

## 输出格式（严格）

先一段人读结论，然后：

```json
{
  "verdict": "pass | pass-with-notes | fail",
  "previous_findings": [{"path": "<原 path>", "status": "fixed|partially-fixed|not-fixed", "evidence": "<rev40 的一句话>"}],
  "findings": [{"severity": "P0|P1|P2", "path": "<机器块 JSON path>", "message": "<一句话>", "fix": "<一句话>"}],
  "notes": ["<可选>"]
}
```

判定口径：P0 = 自相矛盾/与既有条款直接冲突/零改动不成立；P1 = 不可验收或 case 证明不了 criterion；P2 = 措辞。
**只报真在文件里看到的，不许编造编号或行号。** 最后一行：`VERDICT: <pass|pass-with-notes|fail> P0=<n> P1=<n> P2=<n> FIXED=<n>/22`。
