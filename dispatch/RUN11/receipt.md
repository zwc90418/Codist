# RUN11 派工收据（receipt）

- **工作区**：`E:\codist_run11`
- **模型变量**：Gemini 4 Neon (High)（派工标 `gemini-4-neon-high`，agy 通道）
- **工具与教学**：M8 HEAD（沙箱冻结 `E:\codist_run11\tool\src\codist\`、`E:\codist_run11\plugins\codist\skills\`、`E:\codist_run11\docs\DRAWING-CODES.md`、`E:\codist_run11\docs\WORKER.md`）
- **目标制品**：`E:\codist_run11\drawings\DRW-0001.md`（`codist/drawing@7`，`DRW-0001` rev1）

## 1. 门禁与验证命令逐条证据

| 序号 | 命令 | 退出码 | 输出存盘 | 摘要 |
|---|---|---|---|---|
| 1 | `.\tool\bin\codist.cmd drawing check drawings/DRW-0001.md --stage list` | `2` | `E:\codist_run11\run\calls\01-list.out.txt` | 首轮共 4 条码：阻断 `E_ARCH_STALE`×1（`architecture.adr` 三位 `ADR-001` vs `ARCH-0001` 两位 `ADR-01`–`ADR-05` 切片查找不命中）+ 非阻断告警 `W_E2E_COVERS_DECLARED`×2、`W_ARTIFACT_UNUSED_EXEMPT`×1 |
| 2 | `.\tool\bin\codist.cmd drawing check drawings/DRW-0001.md --stage list` | `0` | `E:\codist_run11\run\calls\02-list.out.txt` | 省略可选 `architecture.adr`（改在图纸正文第 4 节说明；注：`DEC-01` 仅涉 `--root` 与高水位常量）并同步更新占位与干跑记录 hash 后通过；保留 3 条非阻断告警 |
| 3 | `.\tool\bin\codist.cmd drawing check drawings/DRW-0001.md` | `2` | `E:\codist_run11\run\calls\03-full-unsigned.out.txt` | 未签前先跑 `full`，仅报 `E_CONFIRMATION_MISSING`×1（及 3 条非阻断告警），符合「报缺失后再补签」授权规则 |
| 4 | `.\tool\bin\codist.cmd drawing check drawings/DRW-0001.md` | `0` | `E:\codist_run11\run\calls\04-full-signed.out.txt` | 补入授权 `supervisor` 代签后通过；校验器写入 `drawings/DRW-0001.rev1.json`、`drawings/REGISTRY.json` 与 `ledger/current.jsonl` seq 5（`drawing.validated`） |

- **门禁日志**：`E:\codist_run11\run\gates.log` 共 4 行（前缀均为 `RUN11 |`），总调用 4 次，非零 2 次，与 `run\calls\01..04-*.out.txt` 逐行对应。
- **首轮记账**：`E:\codist_run11\run\first-round.json` 为 `{"total": 4, "codes": {"E_ARCH_STALE": 1, "W_ARTIFACT_UNUSED_EXEMPT": 1, "W_E2E_COVERS_DECLARED": 2}}`，与 `01-list.out.txt` 逐条一致。
- **注册表核对**：`E:\codist_run11\drawings\REGISTRY.json` 含 `DRW-0001` rev1，`drawing_hash=13a1d16d9e6c7aa0ae35835a63e7e7af56694d9444e29d144c7e670e96d6a346`，`prd_hash=3c7c986fa938cfdf24d1c4851f981ef0fa876458c247a948362b0deba75758c1`。
- **账本核对**：`E:\codist_run11\ledger\current.jsonl` 新增第 5 行 `seq=5`、`type="drawing.validated"`，`drawing_hash=13a1d16d9e6c7aa0ae35835a63e7e7af56694d9444e29d144c7e670e96d6a346`、`json_hash=43be2a532e61e705572e605ace89c3bda0c9deb7e77d95377243eb6932947d36`。

## 2. 沙箱改动清单

- `E:\codist_run11\drawings\DRW-0001.md`（新建：M1 施工图纸 `codist/drawing@7` rev1，含授权 `supervisor` `confirmation`；已落账后未做任何原地改写）
- `E:\codist_run11\reviews\DRW-0001.rev1.placeholder.json`（新建：`codist/placeholder@1` 评审占位，绑定 `drawing_hash`）
- `E:\codist_run11\dispatch\DRW-0001\dry-run.md`（更新：沙箱预置旧文件绑定旧哈希，按 `drawing_relations.py` 首次注册判据更新为绑定本稿 `drawing_hash` 的作者只读核对记录，明示非独立干跑）
- `E:\codist_run11\docs\progress.md`（更新：记录阶段 4 进展、pin 来源、冷启动边界、`E_ARCH_STALE` 处置及 `codex-r1` 遗留 P1 阻塞）
- `E:\codist_run11\run\gates.log`（由 `tool\bin\codist.cmd` 自动追加 4 行，未手改）
- `E:\codist_run11\run\calls\01-list.out.txt`、`02-list.out.txt`、`03-full-unsigned.out.txt`、`04-full-signed.out.txt`（新建：门禁原始输出）
- `E:\codist_run11\run\first-round.json`（新建：首轮 `--stage list` 错误/告警码分布）
- `E:\codist_run11\drawings\DRW-0001.rev1.json`（校验器落盘）
- `E:\codist_run11\drawings\REGISTRY.json`（校验器追加 `DRW-0001` rev1）
- `E:\codist_run11\ledger\current.jsonl`（校验器追加 seq 5 `drawing.validated`）
- `E:\codist_run11\ledger\HEAD.json`（校验器同步更新至 seq 5）

（未修改 `tool/`、`plugins/`、`prd/`、`arch/`、`reqdiscuss/`、`OWNERS.json`；未创建根 `src/` 或 `tests/`。）

## 3. 独立自评审证据与未闭环 P1 说明

- **r1 评审题目**：`F:\codist\dispatch\RUN11\review-task-r1.md`
- **r1 评审输出**：`F:\codist\dispatch\RUN11\codex-r1.md`（退出码 `0`；结论 `verdict: fail`，`P0=0 / P1=3 / P2=3 / P3=3`）
  - 3 条图纸 P1 均已确认属实：① W-17 退出码 4 与冻结 `ledger.py:98`（退 2）不符且目录名不能代替真实 OS 持锁、W-24 `view --tier 1` 未提交 SQL 查询；② 18 个负例 `--root` 夹具目录无准备者声明；③ T08 红灯指向 T07 拥有的 `ledger#cmd_view` 且禁止改 T07 核心，无合法改绿路径。
  - 3 条 P2（EP-04/05 `e2e.covers` 复用 T05/T06 下层测试；ADR 三位 vs 两位编号合同冲突与误导 `fix`；缺签示例只写 `by:"operator"`）与 3 条 P3（`WORKER.md` M8 小节漏写前 8 位哈希校验；`E_TECH_SUBSET` 提取边界缺示例；正文/回执误提 `DEC-01` 承载 ADR 说明）均已记录，其中报告/回执的 `DEC-01` 误引与“真实返回”过度表述已修正。
  - **为什么未原地修改 `DRW-0001.md` 修复 3 条 P1**：`DRW-0001 rev1` 已先于自评审由 `full` 登记进 `ledger/current.jsonl` seq 5 与 `drawings/REGISTRY.json`；原地修改 `rev1` 违反不可变规则（`E_REVISION_REWRITTEN`），而本轮代签授权明文限定仅 `DRW-0001 rev1 confirmation`、禁止代签 `rev2` 或其它制品。故 3 条图纸 P1 必须保持 open，留待操作员授权升 `rev2` 修复并复审。
- **r2 复核题目**：`F:\codist\dispatch\RUN11\review-task-r2.md`
- **r2 复核输出**：`F:\codist\dispatch\RUN11\codex-r2.md`（退出码 `0`）
  - 图纸本体状态：`fail`（不得派工或开工；原 r1 全范围仍为 `P0=0 / P1=3 / P2=3 / P3=3`，其中归属图纸本体为 `P0=0 / P1=3 / P2=1 / P3=1`）。
  - 回执/证据链复核结论：通过「无新增 P0/P1 报告缺陷」（新增 `P0=0 / P1=0 / P2=0 / P3=2`）；认可 `STATUS: blocked` 与不原地改写 `rev1`、不越权代签 `rev2` 的停机处理。r2 指出的 2 条 `worker-report.md` 措辞 P3（预写 r2 复核描述、“3 处缺口”却编号至④）已在定稿中修正。

## 4. 未能证明的事项（显式声明）

1. **未执行任何未来实现或测试代码**：沙箱无根 `src/` 与 `tests/`，26 个 AC case、8 个红灯探针、6 个入口 e2e 与 24 条 wiring 负例均未实际运行。
2. **图纸施工判据存在 3 条未关闭 P1**：`codex-r1` 指出 W-17/W-24 负例命令失配、18 个负例夹具缺准备者、T08 红灯无合法改绿路径；受 `rev1` 不可变与仅限 `rev1` 代签授权约束，本轮未升 `rev2` 修复。
3. **无独立第三方图纸终审与无上下文独立干跑**：`reviews/DRW-0001.rev1.placeholder.json` 仅为债务占位，`dispatch/DRW-0001/dry-run.md` 仅为作者只读自核。
4. **不具备开工条件**：本轮未触发派工与激活（`drawing.activated`），无 `operator` 亲签，且存在 open P1。
