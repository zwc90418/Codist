# RUN8 自评审任务（r3，终审复审）

你是**只读评审者**，工作目录 `E:\codist_run8`。只读、不改文件、**不要运行测试套件或门禁**。
r1 见 `codex-r1.md`（P0=0/P1=4/P2=4），r2 见 `codex-r2.md`（P0=0/P1=3/P2=4）。
作者按 r2 修完并升版到 `DRW-0001` rev3。

## 先核 r2 的 3 条 P1

1. **CLI 装配**：T03/T04 是否已有 `modified`（不只 T05）；CLI 骨架是否仍由 T01 先创建；
   EP-01 的 `resolution_by` 顺序是否仍正确？
2. **W-01 输入**：W-01 的 e2e 是否已改用 `tests/fixtures/event_valid.json`；负例是否改为
   独立夹具（`event_evidence_with_drive.json` / `E_PORT_PATH`），不再与 W-14 共用命令；
   全文是否还有无人创建的输入（如 `dispatch/M1/append.json`）？
3. **T07 红绿**：T07 是否已改为纯验收（不再假称造红），且 AC-07 的断言、七个入口的
   e2e/invoke 仍然齐全？

## 再看有没有新问题

- rev3 的 produces/consumes 闭包、wiring 可达性、负例码、逐 case 点名、steps 顺序、
  ARCH pin、scope、注册 hash 与账本 seq 7 是否仍成立？
- 证据链：`run/gates.log`（8 次调用 + 更正段）、`worker-report.md`、`receipt.md`、
  `REGISTRY.json`（rev1/2/3）是否一致？有没有把 1 次非零写成 0 次、把 rev3 写成 rev2、
  把 warning 写成 pass？
- 退化信号：有没有为过门删断言/步骤/交付物，或把入口/负例/case 写成退化形状？
- skill @7 教学缺口：只记录，不改 skill。

## 要读

`E:\codist_run8\drawings\DRW-0001.md`、`run\gates.log` 末尾、`drawings\REGISTRY.json`、
`ledger\current.jsonl` 尾部、`reviews\DRW-0001.rev*.placeholder.json`、`dispatch\DRW-0001\dry-run.md`、
`docs\progress.md` 末尾、以及 `F:\codist\dispatch\RUN8\{worker-report.md,receipt.md,codex-r1.md,codex-r2.md}`。

## 输出

先给总判（`PASS` / `PASS-WITH-NOTES` / `FAIL`），再按 `P0`/`P1`/`P2`/`P3` 列 finding，
每条写 `文件:行`、问题、证据、建议；对 r2 三条 P1 逐条写“已修/未修/部分修”。
