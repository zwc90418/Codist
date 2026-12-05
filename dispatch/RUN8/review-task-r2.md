# RUN8 自评审任务（r2，复审）

你是**只读评审者**，工作目录 `E:\codist_run8`。只读、不改文件、**不要运行测试套件**。
这是 r1 之后的复审。r1 结论见 `F:\codist\dispatch\RUN8\codex-r1.md`（P0=0、P1=4、P2=4）；
作者按 P1 修完并升版到 `DRW-0001` rev2，P2 只记录（skill 是被测对象，未改）。

## 复审目标

1. **逐条核 r1 的 P1 是否真的修好**（不要只看作者自述）：
   - P1-1 时间线：confirmation `at`、两个 placeholder `at`、`REGISTRY.json` 的 `at`、
     `gates.log` 的更正说明，是否前后一致且不再把“注册后”写成“签前”？
   - P1-2 CLI 承载：`src/codist/ledger.py` 是否由 T01 先创建，T03/T04/T05 是否用
     `modified` 而不是重复 `created`；EP-01 的 `resolution_by` 顺序是否仍与可达链一致？
   - P1-3 T07 越权：T07 是否不再声明 `ledger#events`、不再“实现”读取；EP-07 的
     `created_by` 与 wiring 落点是否一致；T07 是否仍能走遍全部入口 invoke 与 e2e？
   - P1-4 输入夹具：`tests/fixtures/event_valid.json` 是否有创建声明；是否还有
     `dispatch/M1/append.json` 这种无人创建的输入？
2. **有没有修出新问题**：rev2 的 `produces/consumes` 闭包、`E_ARTIFACT_*` 风险、
   wiring 可达性/负例复用、逐 case 点名、steps 顺序、ARCH pin 与 scope 是否仍然成立？
3. **证据链**：`run/gates.log`（6 次调用 + 更正段）、`worker-report.md`、`receipt.md`、
   `drawings/REGISTRY.json`（rev1+rev2）是否互相对得上？有没有把 warning 写成 pass、
   把 1 次非零写成 0 次、漏记调用，或把 rev2 说成 rev1？
4. **skill @7 教学缺口**：与 r1 相同的题目。只记录 skill 缺陷，不改 skill。
5. **退化信号**：有没有为了过门把入口、负例、case 写成退化形状？rev2 的修复有没有
   为了让门禁变绿而删断言/步骤/交付物？

## 要读的文件

- `E:\codist_run8\drawings\DRW-0001.md`（rev2）
- `E:\codist_run8\run\gates.log` 末尾 7 行（6 调用 + 更正段）
- `E:\codist_run8\drawings\REGISTRY.json`、`ledger\current.jsonl` 尾部
- `E:\codist_run8\reviews\DRW-0001.rev1.placeholder.json`、`rev2.placeholder.json`
- `E:\codist_run8\dispatch\DRW-0001\dry-run.md`
- `E:\codist_run8\docs\progress.md` 末尾「阶段 4」与「r1 复评后的更正」
- `F:\codist\dispatch\RUN8\worker-report.md`、`receipt.md`、`codex-r1.md`
- 需要时读 `docs\DRAWING-CODES.md` §8.21/§8.22、`plugins\codist\skills\codist-flow\SKILL.md`

## 输出格式

先给一句总判（`PASS` / `PASS-WITH-NOTES` / `FAIL`），再按 `P0` / `P1` / `P2` / `P3` 列
finding；每条写 `文件:行`、问题、证据、建议。对 r1 四条 P1 逐条写“已修/未修/部分修”。
没有问题的题目明确写“未发现”。
