# 独立复审任务：PRD-0001 rev41（第二修复版）

你是本仓**独立评审者**（只读）。不改文件、不跑测试、不写 Git。

## 背景

- rev39 → 被评 `fail`（P0=5/P1=16/P2=1，`dispatch/M9/REVIEW-PRD39/astra-r1.md`）
- rev40 → 被评 `fail`（P0=2/P1=4/P2=1，`dispatch/M9/REVIEW-PRD39/astra-r2-rev40.md`）
- 本轮对象 **rev41**，只针对 rev40 那 6 条（外加 `previous_findings` 里 4 条未修项）。基线快照：`prd/PRD-0001.rev39.json`。

## 请核对（逐条给 fixed / partially-fixed / not-fixed + 证据句）

1. **P0-a**：REQ-172 的"中断结清"是否已改成**新事件 `dispatch.reconciled`**、明确不写 `dispatch.ended`、
   不改 `DISPATCH_OUTCOMES` 闭集、不影响 `attempts`/退避，且 `REQ-08` 正文未动。
   对照 `src/codist/ledger_shapes.py`（`DISPATCH_OUTCOMES`）与 `src/codist/ledger_view.py`（attempts fold）。
2. **P0-b**：`AC-200` c1 的"零次"是否已收窄为「0 次 Agent 督导调用 + 0 次新增评审**通道**调用」，
   并保留首次进入 `reviewing` 所需的 `review.requested`（并写明复用同一份 `@2` 报告）。
3. **P1-a**：`AC-206` c3 是否让**旧消费者读同一条**新 `supervisor.handover`，断言 `from/to/reason` 与
   `from_session/to_session/reason` 逐项相等。
4. **P1-b**：`AC-204` c2 是否分 stage（普通阶段不加载 L4；`stage=close` + 受管债务才重建并比对 L4）。
5. **P1-c**：`AC-200` c2 是否补了 `affects_current=true` 风险 `note` 触发与无关 note 对照。
6. **P1-d**：`REQ-179` 是否定了计数单位与去重键（同轮双证据只计 1 次、介入后从 0 起算），`AC-205` 是否加了该序列。

## 还要看

7. **零改动**：除 REQ-172…181 / AC-198…207 与 `revision`、版本记录外，是否与前 171 REQ / 197 AC / 其余顶层字段逐项相同。
8. **新引入冲突**：改后的条款是否与 `REQ-08/11/12/13/38/39/72/140/141/142/149/160/162/163/164/169` 冲突。
9. **`criterion` 与 `cases` 一一对应**（cN 集合 = case id 集合）。

## 输出格式（严格）

```json
{
  "verdict": "pass | pass-with-notes | fail",
  "previous_findings": [{"item": "P0-a", "status": "fixed|partially-fixed|not-fixed", "evidence": "<rev41 的一句话>"}],
  "findings": [{"severity": "P0|P1|P2", "path": "<机器块 JSON path>", "message": "<一句话>", "fix": "<一句话>"}],
  "notes": ["<可选>"]
}
```

最后一行：`VERDICT: <pass|pass-with-notes|fail> P0=<n> P1=<n> P2=<n> FIXED=<n>/6`。
只报真在文件里看到的，不许编造。P0 = 自相矛盾/与既有条款冲突/零改动不成立；P1 = 不可验收或 case 证明不了 criterion。
