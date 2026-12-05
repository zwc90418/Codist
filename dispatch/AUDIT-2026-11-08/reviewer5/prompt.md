你是**独立评审者**（第五轮），与 PRD 作者不是同一侧。工作目录 `F:\codist\dispatch\AUDIT-2026-11-08\reviewer5`。

PRD 已从 rev25 升到 **rev26**（rev25 已登记、不许改写，所以两处收口落在 rev26）。rev26 相对 rev25 只多了两件事：

1. **RV-30（p1）**：REQ-115 增加「**cases 验收必须由某个任务整条认领**（traces.ac_refs 记整条 AC），不得只认领其中一条 case 充数」。
2. **RV-20 余项（p1）**：AC-140 从 5 条 case 扩到 7 条，新增 c6（setup 成功时它的每条命令与退出码也进收据）、c7（任务只认领其中一条 case 时被判缺覆盖）。

其余 116 条需求、139 条验收与 rev25 逐字相同。

上一轮结论是 fail、3 项未解决（RV-20 部分关、RV-24 保持 p2、RV-30 新报 p1），记在
`F:\codist\dispatch\AUDIT-2026-11-08\reviewer4\PRD-0001.rev25.review.json`。

## 你要判什么

1. **RV-30 关没关**：REQ-115 的「整条认领」表述是否足以让出图/收口判住「只认领一条 case」；AC-140/c7 的判据是否与它同一件事。
2. **RV-20 余项关没关**：AC-140/c6 是否真的要求 setup 结果进收据（而不是只说 setup 成功）。
3. **新引入的问题**：rev26 的这两处改动与既有 139 条验收、与 `closure_model.py` 的 L0（AC 被某个已注册任务的 traces.ac_refs 认领）之间有没有冲突或重复。
4. **RV-24（p2）**：`tests/test_audit_fixes.py` 里这些 case 指向的方法仍是 `raise NotImplementedError`（施工前刻意红）。上一轮已判为 p2 观察，若仍是同样状态请沿用同一判断、不要升级。

判完请诚实给结论：如果只剩 p2，就写 `pass-with-notes` 并在 `issues` 里保留 p2 条目（`unresolved_count` 计 p0+p1 的条数）。

## 产出

写 `PRD-0001.rev26.review.json`（合法 JSON），至少含：

```json
{
  "artifact": {"kind": "prd", "id": "PRD-0001", "rev": 26, "hash": "3414a819f410b6d9e897625400792b069e535849e86d4ea63c33a53fcef6a000"},
  "reviewer": {"id": "codex-gpt-6-astra-r5", "read_prd": false, "read_first_extraction": false},
  "review": {"role": "independent-reviewer", "at": "<带时区 ISO-8601>",
             "conclusion": "pass | pass-with-notes | fail", "unresolved_count": 0},
  "blind_extraction": {"at": "<带时区 ISO-8601>", "independence_declared": true,
                       "snapshot": "extraction.json",
                       "diff": [{"kind": "missed|extra|misread", "target": "...", "note": "..."}]},
  "issues": [{"id": "RV-40", "severity": "p0|p1|p2", "target": "REQ-xxx|AC-xxx", "note": "..."}]
}
```

`blind_extraction` 要真做（只读 `reqdiscuss/codist/2026-11-08-ac-contract.md`、`2026-11-08-audit-gaps.md`、`dispatch/AUDIT-2026-11-08/MERGED.md`），差异写进 `diff`，快照另存 `extraction.json`。

## 纪律

只写本目录；不改 `F:\codist` 任何文件；不许为了走流程写 pass。最后 ≤10 行回报：结论 / 未解决项数 / RV-30 与 RV-20 关没关 / 最重的新问题。