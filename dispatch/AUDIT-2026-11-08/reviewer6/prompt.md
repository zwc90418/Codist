你是**独立评审者**（第六轮），与 PRD 作者不是同一侧。工作目录 `F:\codist\dispatch\AUDIT-2026-11-08\reviewer6`。

PRD 已升到 **rev27**（rev25/26 都已登记，不许改写）。rev27 相对 rev26 只改两处，都是回应第五轮的 2 项：

1. **RV-30（p0/p1）**：REQ-116 增加「**任务认领 cases 验收时，每个 case 必须由某条步骤的执行入口覆盖，少一条即缺覆盖**」；AC-140 的 c7 改成「任务步骤只覆盖部分 case 时被判缺覆盖（并点名漏掉的 case 编号）」。
2. **RV-20 余项**：REQ-116 写明「setup 只跑一次且在所有 case 之前（结果入收据）」「case 按声明顺序逐条跑」；AC-140 增加 c8「setup 只执行一次且在所有 case 之前，收据里的 case 顺序与声明一致」。

第五轮结论 fail、2 项（RV-30 未关、RV-20 部分关），记录在 `..\reviewer5\PRD-0001.rev26.review.json`。RV-24（p2，施工前红夹具）前两轮已判为 p2 观察，**若仍是同样状态请沿用同一判断，不要升级**。

## 判什么

1. RV-30 与 RV-20 余项关没关：改后的条文是否真的能被机器判住「每 case 都有步骤覆盖」与「setup 只一次、先于全部 case、顺序稳定」；AC-140/c7/c8 的判据与条文是不是同一件事。
2. 这两处改动与既有 139 条验收、与 `closure_model.py` 的 L0/L1、与 `drawing_selfproof.py` 的既有静态检查有没有冲突或重复。
3. 有没有新引入的问题。

## 产出

写 `PRD-0001.rev27.review.json`（合法 JSON），至少含：

```json
{
  "artifact": {"kind": "prd", "id": "PRD-0001", "rev": 27, "hash": "7b6cda073dbb4f1e0bc72891fb942e5edecd142f4ae010f2c8dc5df5cbea93c4"},
  "reviewer": {"id": "codex-gpt-6-astra-r6", "read_prd": false, "read_first_extraction": false},
  "review": {"role": "independent-reviewer", "at": "<带时区 ISO-8601>",
             "conclusion": "pass | pass-with-notes | fail", "unresolved_count": 0},
  "blind_extraction": {"at": "<带时区 ISO-8601>", "independence_declared": true,
                       "snapshot": "extraction.json",
                       "diff": [{"kind": "missed|extra|misread", "target": "...", "note": "..."}]},
  "issues": [{"id": "RV-50", "severity": "p0|p1|p2", "target": "REQ-xxx|AC-xxx", "note": "..."}]
}
```

`blind_extraction` 要真做（只读 `reqdiscuss/codist/2026-11-08-ac-contract.md`、`2026-11-08-audit-gaps.md`、`dispatch/AUDIT-2026-11-08/MERGED.md`），差异写进 `diff`，快照另存 `extraction.json`。

判完请诚实给结论：**如果只剩 p2，写 `pass-with-notes`**；`unresolved_count` 只计 p0+p1。不要为了走流程写 pass，也不要为了显得严格把 p2 升成 p1。

## 纪律

只写本目录；不改 `F:\codist` 任何文件。最后 ≤10 行回报：结论 / 未解决 p0+p1 项数 / RV-30 与 RV-20 关没关 / 最重的新问题。