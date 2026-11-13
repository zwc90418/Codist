STATUS: done

阶段：4 / M1 第一张图纸（`DRW-0001` rev1，`codist/drawing@7`）
最后命令：`.\plugins\codist\bin\codist.cmd drawing check drawings/DRW-0001.md` → 退出码 **0**（full 已落产物并注册）
下一步：独立语义评审、干跑与“具备开工条件”属 M8 派工；本图仅完成注册。

**注册**：已进 `drawings/REGISTRY.json`（rev1，`hash=51c42be7…`，账本 `drawing.validated` seq 5）。
**规模**：7 任务 / 58 步 / 21 交付物 / 7 入口 / 13 接线 / 10 REQ / 13 AC / 26 case。
**门禁**：3 次调用 / **1 次非零**。首轮 `--stage list` 退出 2：`E_DELIVERABLE_INDEX` 2 条、`E_TRIGGER_UNKNOWN` 1 条；修正后 list 退出 0；full 退出 0（仅 7 条 `W_E2E_COVERS_DECLARED` warning）。

**三件事逐条**

- **负例码**：13 条 wiring 都按“这条边真实会返回的码”写：`E_CAPABILITY`、`E_SEGMENT_TAMPERED`、`E_HEAD_MISMATCH`、`E_LEDGER_BUSY`（退出 4）、`E_LEDGER_MISSING`、`E_LEDGER_SCHEMA`、`E_PORT_PATH`。工具**没有**拒绝账本码；没有退化成 `E_FIELD_MISSING`。
- **入口与 e2e**：7 个 `invoke` 都是真实产品入口（`{python} -m codist.ledger append|fold|verify|rotate|read|recover|events`）；e2e 用 `tests/` 验收目标并以 `covers=codist.ledger` 声明，产生预期 warning。没有把入口改写成离线测试套件；T07 集成步同时有 7 条 invoke 与 6 条其他入口 e2e。
- **步骤三件套与顺序**：首轮**没有**撞到 `E_STEP_INTENT` / `E_DONE_WHEN_NO_FAIL` / `E_STEP_CONSUMES_BEFORE_PRODUCE`。red 均为 `-m unittest` 真测试并点名 `AssertionError` 与入口；green 落到测试类/路径/退出码；测试类目标按步骤 `produces.step` 生产、由后续整类 green 消费。
- **退化信号**：未发现。没有为过门改入口、退负例、删 case/步骤/交付物，也没有把 red 改绿。唯一的输入产物改动是 `dispatch/DRW-0001/dry-run.md`：原文件绑定上一轮的 `rev1` 与旧任务切分，留用即假证据；已改写为本图 rev1（hash 前 8 位 `51c42be7`）的作者只读核对记录，并声明它不是独立干跑。

**未证明**：沙箱无 `src/`、`tests/`，26 个 case 与所有 invoke 均未执行，`full` 只做静态校验；独立评审未发生（`reviews/DRW-0001.rev1.placeholder.json` 为 M8 前债务）。confirmation 为 supervisor 代签，`capability_ref` 引用本轮 RUN8 派工。

**自评审**：r1（见 `codex-r1.md`）/ r2（见 `codex-r2.md`）；P0/P1/P2 计数见 receipt。
