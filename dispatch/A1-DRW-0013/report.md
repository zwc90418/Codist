# A①-10 报告：DRW-0013 rev2（M3）

STATUS: done

- 图纸 `drawings/DRW-0013.md` 已从 rev1 / `codist/drawing@6`（PRD rev17 / ARCH rev3）迁到
  rev2 / `codist/drawing@7`（PRD rev33 / ARCH rev19），`drawing_hash=a695503e…`、md
  `4e29c3dc…` / `93209` 字节。
- 4 条 rev1 findings 逐条真修（F1 走“在 declarations 里正当移交”方向；F2 区分能力缺口与坏输入；
  F3 改指绑定 rev17 的独立 PRD 评审收据；F4 把 W-06/W-07 负例改到真的经过
  `machine_pass_rate` / `report_json` 的测试），没有删断言 / case / 交付物 / wiring 边。
- `@7` 从督导探针 149 条迭代到 0：3 → 5 → 3 → 2 → 1 → 0（逐批记录见回执 §2）。
- 干跑 29/29 步、20/20 条 wiring 负例全跑，8 条缺口 G-1…G-8 逐条处置；证据在
  `dispatch/A1-DRW-0013/run/`。
- 自评审两轮：r1 `fail`（P2×2 + notes×2）→ 修 → r2 `pass`（P0/P1/P2/P3 全 0）；
  `reviews/DRW-0013.rev2.review.json` 结论 `pass`、`findings=[]`。
- 自检：`check --stage list` 0 finding、`review check --type drawing --root .` 过、
  `%TEMP%` 副本 `--stage full` pass、目标模块 186 tests OK。
- 没注册、没 Git 写、没碰账本；只写了 `drawings/DRW-0013.md`、`dispatch/DRW-0013/dry-run.md`、
  `dispatch/A1-DRW-0013/**`、`reviews/DRW-0013.rev2.review.json`。

详细回执：[receipt.md](receipt.md)。关键证据：`run/01-check-list.out`、`run/02-review-check.out`、
`run/04-full-copy.out`、`run/dryrun/summary.json`、`run/negatives/summary.json`。
