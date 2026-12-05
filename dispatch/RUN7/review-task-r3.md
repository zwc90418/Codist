# RUN7 图纸自评审任务（r3）

你是 RUN7 的独立只读评审者。工作目录是沙箱 `E:\codist_run7`，只读、不要修改任何文件；**不要运行测试套件**，也不要运行 `codist drawing check` 去重新注册。请只读文件、比对证据。

## 背景

- 阶段 4：只写 M1 的第一张施工图纸 `drawings/DRW-0001.md`，schema `codist/drawing@7`；输入冻结：PRD rev1、ARCH rev1、plan 已确认。
- r1 审 rev1（fail，P0 0 / P1 3 / P2 5）；r2 审 rev2（fail，P0 0 / P1 2 / P2 4）。作者按 r2 修出 **rev3**：
  - rev3 `drawing_hash=fcf90ee72a4337733da42c52bcfe18fe9f76954078a243dc489ac2491325de51`，已注册进 `drawings/REGISTRY.json` 与账本 `drawing.validated`（seq 7）；rev1/rev2 保留为历史。
  - r2 P1-01 的三条：W-01 改成 `hash --content` 的缺 content（canonical 边）；W-03 改接 `ledger_shapes#validate_envelope` 的缺 hash（封套校验边）；W-12 改成 `query` 缺 `--sql`；并删掉不再使用的 `missing_sql.json` 夹具。
  - r2 P2-03：`docs/progress.md` 的 §3–§6 逐条明细已加“run5 之前生成快照、未按 rev3 重算”的明确标注，M1 认领数以 §2 + RUN7 段为准。
  - 仍未修：P1-03（DRAWING_CODES 闭集不含账本业务码）、P2-02（插件入口不自动写 gates.log）、P2-05（§8.21 AST 说明与实现的冷启动豁免不一致）、r2 新增的 skill 字段写法（arch.id / task.scope）。
- 相关文件：`drawings/DRW-0001.md`、`drawings/DRW-0001.rev3.json`、`drawings/REGISTRY.json`、`run/gates.log`、`run/_list3.out.txt`、`run/_full3.out.txt`、`docs/progress.md`、`dispatch/DRW-0001/dry-run.md`、`reviews/DRW-0001.rev3.placeholder.json`、`ledger/current.jsonl`、`tool/src/codist/`（合同实现，可读）。

## 请复核

1. **r2 P1-01 是否关闭**：W-01/W-02/W-03/W-12 的 negative 命令是否分别绑定其 `to` 边的责任（canonical 缺 content、封套校验缺 actor/hash、query 缺 --sql）？还有没有“命令与边无关”的条目？
2. **是否因修 P1-01 引入新问题**：W-03 改接 `ledger_shapes` 后，`canonical#content_hash` 是否仍被 W-01 消费、`ledger_shapes` 是否仍可达；13 个负例是否仍各不相同；11 个夹具是否仍全部被 created 覆盖且无多余。
3. **P2-03 是否关闭**：§3–§6 的历史快照标注是否清楚、与 §2/RUN7 的 rev3 事实是否冲突。
4. **P1-03/P2-02/P2-05 及 skill 字段缺口**：请明确哪些是图纸可修复、哪些是 tool/skill 合同缺陷（作者不能改工具/skill）。不要要求作者伪造业务码或预写测试。
5. **忠实性**：rev2→rev3 是否只改了负例/夹具/progress，而没有删 case/AC/断言、篡改 red/green、把没跑的测试写成已跑？26 个 case 是否仍全部保留？
6. **注册证据**：rev3 hash、registry、账本 seq 7、PRD/ARCH pin、两版快照是否自洽；有没有手改 `ledger/`/`REGISTRY`/`prd/`/`arch/` 的痕迹？

## 输出

- findings 按 P0/P1/P2/P3 分级；每条给文件与行号/JSON path。
- 最后给一句结论：`pass` / `pass-with-notes` / `fail`，并列出 P0/P1/P2 计数；请把“图纸缺陷”和“tool/skill 合同缺陷”分开数。
