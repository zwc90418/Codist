# A①-11 报告：DRW-0014 rev2（M4）

STATUS: done

- 图纸 `drawings/DRW-0014.md` 已从 rev1 / `codist/drawing@6`（PRD rev19 / ARCH rev4）迁到
  rev2 / `codist/drawing@7`（PRD rev33 / ARCH rev19），`drawing_hash=fa9746bd…`、md
  `55e29785…` / `124242` 字节。
- 4 条 rev1 补审 findings 逐条真修：F1 把“回滚缺影响面即拒”如实收窄到 T05 影响面门并写清
  arch schema 的边界；F2 把矩阵改成“三档×四通道×两个 hold 制品”，PRD/ARCH 注册入口用两个
  既有注册测试复跑；F3 按 dispatch/closure 两个真实调用点重接 W-25/W-26 并新增 EP-14/EP-15、
  W-38…W-41；F4 历史断言改绑不可变 `arch/ARCH-0001.rev19.md`、`arch rebuild` 改 `--dry-run`。
  没有删断言 / case / 交付物 / wiring 边。
- `ledger#main` 双属主：T08 的声明移除，交给真正交付 `ledger_core.py` 的 T07；`%TEMP%` 副本
  `DRW-0014 --stage full` pass、`DRW-0001 --stage full` exit 0，`E_OWNER_DUPLICATE` 归零。
- `@7` 从督导探针 223 条迭代到 0：96 → 35 → 2 → 4 → 2 → 1 → 0（逐批记录见回执 §3）。
- 干跑 44/44 步、41/41 条 wiring 负例全跑，6 条缺口 G-1…G-6 逐条处置；证据在
  `dispatch/A1-DRW-0014/run/`。C-11 在评审记录落盘前按设计 exit 2，落盘后
  `run/01-check-list.out` = pass。
- 自评审一轮：codex `gpt-6-astra` / high / read-only，`conclusion: pass`，
  P0/P1/P2/P3 全 0、`findings: 0`；`reviews/DRW-0014.rev2.review.json` 已落盘，
  `review check --type drawing --root .` 过。
- 自检：`check --stage list` 0 finding、`%TEMP%` 副本 `--stage full` pass、目标模块 234 tests OK。
- 没注册、没 Git 写、没碰账本；只写了 `drawings/DRW-0014.md`、`dispatch/DRW-0014/dry-run.md`、
  `dispatch/A1-DRW-0014/**`、`reviews/DRW-0014.rev2.review.json`。

详细回执：[receipt.md](receipt.md)。关键证据：`run/01-check-list.out`、`run/02-review-check.out`、
`run/04-full-copy.out`、`run/dryrun/summary.json`、`run/negatives/summary.json`、`run/05-target-tests.out`。
