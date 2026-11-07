# DONE — M5 D0

审计记录 `reviews/PRD-0001.rev22.review.json` 已完成并通过机器判据（`validate.py` 0 findings；注册口 `_record_findings` 0 findings / 0 pending），`artifact.hash=82003cb6…`，`blind_extraction.at=2026-11-07T18:45:22+08:00`，rev22 未注册。

未决项：

1. rev22 注册后需重钉里程碑 PRD pin（21→22）并重生成 `docs/PROGRESS.md`，否则 `milestones check` / `plan --check` 退 2。
2. rev21 仍缺正式评审记录（只有 placeholder），需督导裁决历史评审债的处置。
3. 盲抽取把 #07 读成 M5 总范围、首次抽取窄化到 REQ-106；记录取 `kept` 保留首次归因，是否扩展 `source_refs` 待裁决。
4. `_produced` 只覆盖 DRW-0011 的 3 个模块能力；其余 12 张图未登记 `produces[]`，如需扩充应在图纸侧补，不能由评审记录补。
5. `#02`/`#04` 当前 coverage 判 `out_of_scope`（与 R1 收据 §5 的历史表不同），以哪份为准待裁决。
