STATUS: done

阶段：4 / M1 第一张图纸（`DRW-0001` **rev4**，`codist/drawing@7`）
最后命令：`.\plugins\codist\bin\codist.cmd drawing check drawings/DRW-0001.md` → 退出码 **0**（rev4 落产物并注册）
下一步：独立语义评审、干跑与“具备开工条件”属 M8 派工；本图仅完成注册。

**注册**：`drawings/REGISTRY.json` 有 rev1–rev4；当前 rev4 `hash=e121dbe6…`，账本 `drawing.validated` seq 8。
**规模**：7 任务 / 58 步 / 22 交付物 / 7 入口 / 14 接线 / 10 REQ / 13 AC / 26 case。
**门禁**：**10 次调用 / 1 次非零**（rev1 list×2、rev1 full、rev2 list/full/list、rev3 list/full、rev4 list/full）。
首轮 `--stage list` 退出 2：`E_DELIVERABLE_INDEX` 2 条、`E_TRIGGER_UNKNOWN` 1 条；其余 9 次退出 0（仅 7 条 `W_E2E_COVERS_DECLARED` warning）。

**三件事逐条**

- **负例码**：14 条 wiring 都按“这条边真实会返回的码”写：`E_CAPABILITY`、`E_SEGMENT_TAMPERED`、`E_HEAD_MISMATCH`、`E_LEDGER_BUSY`（退出 4）、`E_LEDGER_MISSING`、`E_LEDGER_SCHEMA`、`E_PORT_PATH`。没有退化成 `E_FIELD_MISSING`。
- **入口与 e2e**：7 个 `invoke` 都是真实产品入口（`{python} -m codist.ledger append|fold|verify|rotate|read|recover|events`）；e2e 用 `tests/` 验收目标并以 `covers=codist.ledger` 声明，产生预期 warning。没有把入口改写成离线测试套件；T07 集成步同时有 7 条 invoke 与 6 条其他入口 e2e。
- **步骤三件套与顺序**：10 次调用中**没有**撞到 `E_STEP_INTENT` / `E_DONE_WHEN_NO_FAIL` / `E_STEP_CONSUMES_BEFORE_PRODUCE`。build 任务的 red 是 `-m unittest` 真测试并点名 `AssertionError` 与入口；T07 是纯验收，不造假红。
- **退化信号**：没有为过门削弱断言或删除入口/负例/case。rev3 的负例复用修正、T07 由假红改为纯验收（保留全部 case 与入口验证）、rev4 的 CLI `modified` 都是为消除假证据；T07 的 red→green 是评审纠正的职责调整，不是把失败改成通过。

**自评审轮次**
- **r1**（`codex-r1.md`）：P0=0 / P1=4 / P2=4 → 修后 rev2。
- **r2**（`codex-r2.md`）：P0=0 / P1=3 / P2=4 → 修后 rev3。
- **r3**（`codex-r3.md`）：P0=0 / P1=1 / P2=4 → 修后 rev4。
- **r4**（`codex-r4.md`）：**PASS-WITH-NOTES，P0=0 / P1=0 / P2=3 / P3=2**（P2 全部是 skill 教学缺口，只记录未改 skill；P3 是文案与证据溯源建议，文案已按评审改写）。

**未证明**：沙箱无 `src/`、`tests/`，26 个 case 与所有 invoke 均未执行，`full` 只做静态校验；独立评审未发生（`placeholder` 为 M8 前债务）；confirmation 为 supervisor 代签（`capability_ref` 引用 RUN8 派工），不声称已具备开工条件。
