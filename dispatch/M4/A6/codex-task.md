# A6 收口复核（只读，窄口径）

> 只读：不得改文件、不得写账本、不得提交。仓库根 `F:\codist`。
> 背景：M4 已 `closure confirm --milestone M4`（`milestone.closed` seq174，账本 174），
> `closure check --milestone M4 --json` → `ok:true / closed:true / gaps:[] / event_digest_matches:true`，
> 12 REQ / 17 AC / 42 条任务证据；全量 2035 tests OK；13 张图 `--stage list` 全 0。
> 本轮只判收口记录与账本/图纸是否一致、有没有把未验证说成已验证。

## 请判

1. `docs/closure/M4.json` 的 `milestone`/`status`/`ledger_seq`/`evidence_digest`/`content_digest`
   是否与账本 seq174 的 `milestone.closed` 事件一致；`event_digest_matches` 的依据是否成立。
2. `closure check` 的 42 条 evidence 是否覆盖 12 个 M4 REQ 与 17 个 AC；有没有 `deferred`/`ac_deferred`
   把该验的条目降级；有没有 AC 只靠“别的测试顺带”而没有绑定 `expected.run`。
3. 图纸 `drawings/DRW-0014.md` 的 `drawing.validated`（seq173）与 `closure` 收集到的任务是否一致；
   注册后是否改过图纸内容（账本 hash vs 文件 hash）。
4. 收口是否在“PRD rev19 占位评审”与“ARCH rev4 待评审”两个已知缺口未清的情况下仍被如实记录
   （`reviews/REVIEW-DEBT.json` 15 条、`reviews/*.placeholder.json`），而不是被写成“已评审”。
5. 有没有未提交改动被 `closure` 当成证据（工作树与证据时点）；若有，指出。
6. 若一致，写 `ACCEPT`；否则给 P0/P1/P2 + 文件:行 + 复现。

## 输出

P0/P1/P2 分组 + 最后一行 `P0=<n> P1=<n> P2=<n> ACCEPT|REJECT`。
