# DRW-0004 rev6 独立评审任务（A①-7，第 3 轮）

你是独立评审者。**只读**，不跑测试套件，不改任何文件，不用 Git。仓库根是 `F:\codist`；所有路径用仓库相对 POSIX。

第 2 轮（`dispatch/A1-DRW-0004/codex-r2.md`）结论 fail，5 条 finding；本轮已逐条改：

- **F-01**：W-02 的 `error_code` 改为真实码 `E_SEGMENT_TAMPERED`（`ledger_core.PayloadSchemaError.code`）；
  负例改为 `tests.test_event_payload_shapes.PerTypeShapeTest.test_missing_required_key_code_is_segment_tampered`，
  该测试对每条事件逐一断言 `E_SEGMENT_TAMPERED`，不只断言“抛异常”。
- **F-02**：`drawing.close_drawing` 增加收口任务门：最后一条 integration（否则最后一个任务）
  必须有 `task.accepted`，否则拒收，不写 `drawing.closed`/handover 快照。`ac92_probe.py`
  新增“已注册但 T05 未受理 → close 拒；补 task.accepted 后才写 handover”的对照；源码常量测试
  改为保持注册产物不变、连续写两份不同常量，断言 `owner_of` 结果不变；块内 handover 改动才改属主。
- **F-03**：`closure_model._task_findings` 的“红转绿配对”分支不再绕过已声明的 `expect_code`：
  声明了码的负例实际退 0 时直接报缺口，不走 `red_control_flipped`。`tests/test_expect_code.py`
  新增该反例。
- **F-07**：`case_results` 的 `ok` 现在包含 `expect_code` 匹配；新增测试断言错码时
  `entries[0].ok is False` 且 finding 非空。
- **F-08**：`drawings/DRW-0004.md` 的 T03 增补 `src/codist/dispatch.py` 交付物，T04 增补
  `src/codist/closure.py`、`src/codist/closure_model.py` 交付物，均带 `infrastructure{owner,reason}`
  与 REQ 回指（REQ-73 / REQ-75）。
- F-06 维持上轮处置：`dispatch/DRW-0004/dry-run.md` 末尾有两段说明，C-14 失败输出保留为历史证据。

## 对象

- `drawings/DRW-0004.md`：`codist/drawing@7`、`revision=6`、`drawing_hash=5c35a5efb87ecea56ff55b75bef2193397908c45975572bbed0adb88db676164`，pin PRD-0001 rev33 / ARCH-0001 rev19。
- `reviews/DRW-0004.rev5.review.json`、`dispatch/A1-DRW-0004/codex-r1.md`、`codex-r2.md`。
- `dispatch/DRW-0004/dry-run.md`、`dispatch/A1-DRW-0004/run/dryrun/`。
- `dispatch/A1-DRW-0004/tools/ac92_probe.py`、`ac94_probe.py`、`build_rev6.py`。
- `src/codist/drawing.py`、`dispatch.py`、`closure.py`、`closure_model.py` 的本轮改动。
- `tests/test_drawing_lifecycle.py`、`tests/test_expect_code.py`、`tests/test_owner_handover.py`、`tests/test_event_payload_shapes.py` 的本轮改动。
- `arch/ARCH-0001.md` 的 `modules`/`layers`；`prd/PRD-0001.md` 的 REQ-39/73/74/75 与 AC-55/92/93/94。

## 要判什么

1. **上轮 5 条 finding 是否真正关闭**：逐条核对代码/测试/图纸，不只看文案。
   - 特别看 `close_drawing` 的收口任务门是否真的在写事件前拒绝、受理后才写 handover；
   - `expect_code` 的红转绿绕过是否真的堵住；case 收据 `ok` 是否与文本结论一致；
   - 三个新增交付物是否覆盖实际改动文件且 REQ 回指正确。
2. **`@7` 迁移**：步骤三件套、交付物索引、wiring 负例码、created 覆盖、入口/模块可达；
   没有删除/改弱既有断言、case、交付物、scope。
3. **生产改动风险**：`close_drawing` 的收口任务门会不会误伤没有任务/没有 integration 的既有夹具；
   `dispatch.once` 的收口门是否只拦未重开的图；`closure_model` 的 `expect_code` 未声明时行为是否不变；
   新增字段是否可能破坏既有收据消费者。
4. **上游 pin 与契约**：PRD rev33（`133accf1…`）、ARCH rev19（`9377c816…`）与机器块、账本一致。
5. **干跑与签名**：每个任务/步骤是否有 cmd/exit/输出摘要；`confirmation.at` 是否晚于 dry-run mtime；
   最终 `drawing_hash` 与 `confirmation.drawing_hash` 是否一致。
6. **新引入的 P0/P1/P2**。

## 输出

- 第一行 `CONCLUSION: pass` / `pass-with-notes` / `fail`；
- 然后 `FINDINGS: N`；
- 每条 finding 用表格：`severity | id | path:line | 证据 | 为什么 | 怎么修`；severity 只用 P0/P1/P2/P3；
- 没有 finding 就写 `FINDINGS: 0`，不要凑数；
- `NOTES:` 可写非阻断说明。

不要运行 `unittest` / `pytest` / 任何写盘命令；不要用 Git；只读文件、`--help` 与文本检索。
