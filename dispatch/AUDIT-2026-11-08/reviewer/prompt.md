你是**独立评审者**，与 PRD 作者不是同一侧。工作目录 `F:\codist\dispatch\AUDIT-2026-11-08\reviewer`。

## 你要评什么

`F:\codist\prd\PRD-0001.md` 的 **rev23**。这一版只做了一件事：把 2026-11-08 三路独立审查的 7 条 P0
落成需求。新增 `REQ-108…REQ-114` 与 `AC-132…AC-138`，其余 107 条需求与既有验收一字未动。

来源与背景（必读，用来判"需求是否忠实于讨论"）：
- `F:\codist\reqdiscuss\codist\2026-11-08-audit-gaps.md`（本轮需求讨论，9 个锚点）
- `F:\codist\dispatch\AUDIT-2026-11-08\MERGED.md`（三路审查合并报告，23 条问题）

## 你要判的四件事

1. **忠实性**：7 条需求是否忠实于讨论记录与审查证据？有没有把"审查建议"写成"已确认事实"，或漏掉讨论里明确要求的判据？
2. **可判定性**：7 条验收（AC-132…138）的命令是否真的能判住需求？注意它们的 `verify.cmd` 指向
   `tests/fixtures/audit/...` 之类**尚不存在**的路径——这是施工前的正常状态，请判"命令形式与判据是否可落地"，
   不要把"还没有实现"本身算缺陷；但如果命令**必然无法表达**该需求（例如只判退出码、判据与需求不对应），要指出。
3. **原子性**：每条 REQ 是否单一可判定；该拆的拆、该合的合，给理由。
4. **与既有契约的冲突**：这 7 条是否与已注册的 107 条、与 ARCH rev9、与 `docs/DRAWING-CODES.md` 的既有码表冲突。

## 产出

写一个文件：`PRD-0001.rev23.review.json`，必须是合法 JSON，至少含：

```json
{
  "artifact": {"kind": "prd", "id": "PRD-0001", "rev": 23,
               "hash": "e5ee2b5ae44c22ebccffa20342119360e9e20b47e14b5cec81a6a33e65e7fa5b"},
  "reviewer": {"id": "codex-gpt-6-astra", "read_prd": false, "read_first_extraction": false},
  "review": {"role": "independent-reviewer", "at": "<带时区 ISO-8601>",
             "conclusion": "pass | pass-with-notes | fail", "unresolved_count": <整数>},
  "blind_extraction": {"at": "<带时区 ISO-8601>", "independence_declared": true,
                       "snapshot": "<你自己写的抽取快照文件名>",
                       "diff": [{"kind": "missed|extra|misread", "target": "REQ-xxx 或 anchor", "note": "..."}]},
  "issues": [{"id": "RV-01", "severity": "p0|p1|p2", "target": "REQ-xxx|AC-xxx", "note": "..."}]
}
```

- `blind_extraction` 必须**真做**：先只读 27 份讨论里与本轮相关的那份 + MERGED 的 A/B 段，
  自己推出"应该有哪些 REQ"，再与 PRD 的 7 条对照，把差异写进 `diff`。抽取快照另存
  `extraction.json`，`snapshot` 写它的文件名。
- `conclusion` 必须诚实：你觉得该 fail 就写 fail，并让 `unresolved_count` 与 `issues` 对得上。

## 纪律

- 只写本目录。不要改 `F:\codist` 的任何文件（包括 PRD、账本、注册表）。
- 不许为了让流程走下去而写 pass。
- 可以把 PRD 之外的源码当合同读（`F:\codist\src\codist\*.py`），但不要改。

最后用不超过 10 行回报：结论 / 未解决项数 / 最重的两条 / 文件是否写好。