# RUN8 自评审任务（r4，终审复审）

你是**只读评审者**，工作目录 `E:\codist_run8`。只读、不改文件、**不要运行测试套件或门禁**。
r3 见 `codex-r3.md`（P0=0 / P1=1 / P2=4 / P3=2）；作者按 r3 修完并升版到 `DRW-0001` rev4。

## 先核 r3 的 P1 与 P2-1

1. **P1**：T02/T06 是否都补了 `modified`（verify/recover 子命令）；append/fold/rotate/verify/
   read/query/events/recover 八个子命令是否都有“首次使用前”的承载任务（T01 骨架 + T02–T06 修改）？
2. **P2-1**：T07 首步是否已改为“创建 AC-07 验收测试并跑 EP-07”，与 `declarations.created`
   的测试归属一致；AC-07 两 case、断言、七个入口 e2e/invoke 是否仍在？
3. **P3-1**：图纸正文“每个任务先红”是否已限定为 build 任务并说明 T07 例外；worker-report
   是否仍在绝对否定？

## 再看有没有新问题

- rev4 的 produces/consumes、wiring 可达、负例码与复用、逐 case、steps 顺序、ARCH pin、
  scope 是否仍成立？`drawings/REGISTRY.json` 的 rev4 hash 与账本 seq 8 是否一致？
- 证据链：`run/gates.log`（10 次调用 + 更正段）、`worker-report.md`、`receipt.md` 是否
  一致（10 次 / 1 次非零 / rev4）？有没有 warning 写成 pass、漏记、或把 rev4 写成旧版？
- 退化信号：有没有为过门删断言/步骤/交付物，或把入口/负例/case 写成退化形状？
- skill @7 教学缺口：只记录，不改 skill。

## 要读

`E:\codist_run8\drawings\DRW-0001.md`、`run\gates.log` 末尾、`drawings\REGISTRY.json`、
`ledger\current.jsonl` 尾部、`reviews\DRW-0001.rev*.placeholder.json`、`dispatch\DRW-0001\dry-run.md`、
`docs\progress.md` 末尾、以及 `F:\codist\dispatch\RUN8\{worker-report.md,receipt.md,codex-r1.md,codex-r2.md,codex-r3.md}`。

## 输出

先给总判（`PASS` / `PASS-WITH-NOTES` / `FAIL`），再按 `P0`/`P1`/`P2`/`P3` 列 finding，
每条写 `文件:行`、问题、证据、建议；对 r3 的 P1 与 P2-1 逐条写“已修/未修/部分修”。
