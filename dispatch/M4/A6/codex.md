P0

无。

P1

无。

P2

无。当前工作树有 4 个未提交的 `dispatch/M4/A4/*` 改动，但其时间为收口后 20:10–20:11 UTC；收口证据时间是 20:04:04 UTC，且改动不在证据依赖路径中。

1. [M4.json](F:/codist/docs/closure/M4.json:683) 的 `evidence_digest`、`ledger_seq=174`、`milestone=M4`、`status=closed` 与 [ledger seq174](F:/codist/ledger/current.jsonl:174) 一致。事件只携带 `milestone_id` 和 `evidence_digest`；`content_digest` 是投影字段，重算结果仍为 `7fec…d9a23`。证据摘要重算为 `23e5…1ad66`，与事件一致，`event_digest_matches` 依据成立。[HEAD](F:/codist/ledger/HEAD.json:1) 也为 seq174。

2. M4 覆盖 12 REQ、17 AC；收口投影共 59 条：42 条 task evidence + 17 条 AC evidence，全部 `actual_exit=0`，`deferred=[]`、`ac_deferred=[]`。[图纸 scope](F:/codist/drawings/DRW-0014.md:1198)列出完整 REQ/AC 集合；每个 AC 都有 `expected.run`，AC-125 的 T08 复跑也明确标作覆盖性收口，而非独占证明。[说明](F:/codist/drawings/DRW-0014.md:82)

3. [seq173](F:/codist/ledger/current.jsonl:173) 的 `drawing_hash=16f0…7d9c6`、`json_hash=4075…7f76a1` 与当前 `DRW-0014.md` 机器块和 rev1 JSON 文件重算值一致；注册后未发现图纸内容漂移。

4. 两个评审缺口被如实保留：[PRD rev19 placeholder](F:/codist/reviews/PRD-0001.rev19.placeholder.json:8)、[ARCH rev4 placeholder](F:/codist/reviews/ARCH-0001.rev4.placeholder.json:8) 都明确写“尚未评审”。[REVIEW-DEBT](F:/codist/reviews/REVIEW-DEBT.json:181) 共 15 条，状态为 13 `unreviewed` + 2 `placeholder`，没有写成 `reviewed` 或 `accepted`。

5. 未提交改动仅在 `dispatch/M4/A4/`，且晚于收口时点；没有证据表明 closure 把这些改动当成收口证据。

P0=0 P1=0 P2=0 ACCEPT