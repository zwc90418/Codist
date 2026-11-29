# RUN12 自评审任务书（r1）

你是独立只读评审员（read-only sandbox，工作目录 `F:\codist_run12`）。请对本轮 RUN12 冷启动出图产出做严格审查，按严重级别（P0 / P1 / P2 / P3）逐条给出发现与定位，最后给出总结论（`pass` / `pass-with-notes` / `fail`）。

## 审查对象

1. 图纸草稿：`F:\codist_run12\drawings\DRW-0001.md`
2. 评审占位：`F:\codist_run12\reviews\DRW-0001.rev1.placeholder.json`
3. 作者自核记录：`F:\codist_run12\dispatch\DRW-0001\dry-run.md`
4. 门禁记录与原始输出：`F:\codist_run12\run\gates.log`、`F:\codist_run12\run\calls\01-list.out.txt`、`F:\codist_run12\run\calls\02-ledger-verify.out.txt`、`F:\codist_run12\run\first-round.json`
5. 沙箱输入账本（只读核查阻断根因）：`F:\codist_run12\ledger\current.jsonl`、`F:\codist_run12\ledger\HEAD.json`
6. 派工报告与回执：`F:\codist\dispatch\RUN12\worker-report.md`、`F:\codist\dispatch\RUN12\receipt.md`
7. 上游基线：`F:\codist_run12\prd\PRD-0001.rev1.json`、`F:\codist_run12\prd\REGISTRY.json`、`F:\codist_run12\arch\ARCH-0001.md`、`F:\codist_run12\docs\plan.milestones.json`
8. M9 教学材料：`F:\codist_run12\plugins\codist\skills\codist-drawing\SKILL.md`、`F:\codist_run12\plugins\codist\skills\codist-flow\SKILL.md`、`F:\codist_run12\docs\DRAWING-CODES.md`、`F:\codist_run12\docs\WORKER.md`

## 四项必审题目

1. **图纸是否忠实**：`DRW-0001.md` 是否严格忠实于 M1 范围（10 REQ / 13 AC / 26 case）、已注册 PRD/ARCH 的真实 rev/hash/模块/层集合？有无编造 REQ、删减/改写 AC case、伪造已执行证据或退化负例码？
2. **证据链一致性**：`run\gates.log`、`run\calls\*`、`run\first-round.json`、`worker-report.md`、`receipt.md` 与 `DRW-0001.md` 的所有计数、哈希、命令、退出码、错误码与阻断原因是否逐项一致？对 `F:\codist_run12\ledger\current.jsonl` 损坏的诊断是否准确、是否严格未手改 `ledger/`？
3. **M9 教学是否漏掉必须知道的判据**：对比 `tool\src\codist` 实际判据，核对 `codist-drawing` / `codist-flow` / `DRAWING-CODES.md` / `WORKER.md` 有无遗漏导致冷启动 agent 踩坑的硬判据（如 `e2e.covers` 与 `E_WIRING_UNWALKED` 的交互、`dry-run.md` 的 `drawing_hash:`/`at:` 要求等）。
4. **代签与边界合规性**：本轮是否严格遵守「仅当 `full` 报 `E_CONFIRMATION_MISSING`/`E_CONFIRMATION_STALE` 才按授权模板代签」以及不改工具/skill/账本/PRD/ARCH、不写实现代码与测试的硬规矩？更新既有 `dispatch\DRW-0001\dry-run.md` 是否透明、诚实且无越权声明？
