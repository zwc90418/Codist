# DRW-0004 rev6 独立评审任务（A①-7，第 2 轮）

你是独立评审者。**只读**，不跑测试套件，不改任何文件，不用 Git。仓库根是 `F:\codist`；所有路径用仓库相对 POSIX。

上一轮（`dispatch/A1-DRW-0004/codex-r1.md`）结论 fail，4 条 finding：F-01（wiring 目标/负例路径不真）、
F-02（AC-92 缺收口未完成/派工拒绝/源码常量）、F-03（expect_code 只由探针自证）、F-06（干跑残留
T01-C-14 失败未处置）。本轮已按这 4 条改：

- **F-01**：W-02 的 `to` 改为真实存在且被 `validate_payload` 使用的 `ledger_core#validate_payload`
  （T03 的 `authority_of` 同步）；W-01 负例改走 `{python} -m codist.drawing check ... --root tests/fixtures/close-cycle`
  真入口（退 2 / `E_TRACE_UNKNOWN`），W-04 复用同一条命令并在 `negative_case` 写明「同一条命令」。
- **F-02**：生产 `src/codist/dispatch.py` 的 `once()` 在 runner 之前读本图 `drawing.closed/reopened`，
  已收口且未重开时抛 `E_SCOPE_FROZEN`、不写 `dispatch.requested`；`tests/test_drawing_lifecycle.py`
  新增 `test_closed_drawing_rejects_dispatch_before_runner`。`dispatch/A1-DRW-0004/tools/ac92_probe.py`
  新增未注册块不能 close、未注册承接图不移交、注册后改指、真实源码常量文件不参与派生。
- **F-03**：生产 `src/codist/closure.py` 采集 stderr 首行码并带进证据；`src/codist/closure_model.py`
  的 `l1_closure` / `case_results` 比较 `expect_code`，`evidence_entries` 对未声明码记 `code_undeclared`。
  `tests/test_expect_code.py` 新增模型/收据/真实子进程三组断言；`ac94_probe.py` 的
  `ProductionConsumerTest` 直接调生产判定器。
- **F-06**：`dispatch/DRW-0004/dry-run.md` 末尾追加处置：T01-C-14 是修 F-02 前的预跑，因 rev6 尚未注册
  导致 7 个属主断言失败；该步骤已删除，改用 `tests.test_ownership` + `ac92_probe`，失败输出保留为历史证据。

## 对象

- `drawings/DRW-0004.md`：`codist/drawing@7`、`revision=6`、`drawing_hash=76b2796330ceaea868184249a621b31e06a6a795a54fa901069245a3b563dafb`，pin PRD-0001 rev33 / ARCH-0001 rev19。
- `reviews/DRW-0004.rev5.review.json`：上一轮补审记录（F-01…F-05）。
- `dispatch/DRW-0004/dry-run.md`：rev6 干跑记录（含最终 hash 与 C-14 处置）。
- `dispatch/A1-DRW-0004/run/dryrun/`：逐步骤原始输出。
- `dispatch/A1-DRW-0004/tools/ac92_probe.py`、`ac94_probe.py`、`build_rev6.py`。
- `src/codist/dispatch.py`、`src/codist/closure.py`、`src/codist/closure_model.py` 的本轮改动。
- `tests/test_drawing_lifecycle.py`、`tests/test_expect_code.py`、`tests/test_owner_handover.py` 的本轮改动。
- `arch/ARCH-0001.md` 的 `modules`/`layers`；`prd/PRD-0001.md` 的 REQ-39/73/74/75 与 AC-55/92/93/94。

## 要判什么

1. **上轮 4 条 finding 是否真正关闭**，尤其：
   - F-01：`ledger_core#validate_payload` 是否真的存在且被负例调用；W-01 负例是否真的经过 `drawing` 入口；
     复用命令是否有说明。
   - F-02：`dispatch.once` 的收口门是否在 runner/写事件之前；新增测试是否真的断言 runner 未执行、
     无 `dispatch.requested`；AC-92 的「未完成收口不能移交」「属主变化」「源码常量不参与」是否各有真断言。
   - F-03：`expect_code` 是否真的进生产判定器；错码/错退出码/未声明码/半账本是否分别有断言；
     是否还有只由探针自证的路径。
   - F-06：C-14 失败证据是否被如实解释；删步骤是否等于删断言/删交付物。
2. **`@7` 迁移**：步骤三件套、交付物索引、wiring 负例码、created 覆盖、入口可达、模块可达；
   没有删除/改弱既有断言、case、交付物、scope。
3. **生产改动的风险**：`dispatch.once` 的收口门是否会把重开后的图误拦、是否影响幂等重放；
   `closure_model` 的 `expect_code` 是否只对声明了码的证据生效、未声明时行为不变；
   `evidence_entries` 新增字段是否破坏既有收据消费者。
4. **上游 pin 与契约**：PRD rev33（`133accf1…`）、ARCH rev19（`9377c816…`）与机器块、账本一致；
   `modules`/`layers` 都在 ARCH rev19 集合内。
5. **干跑与签名**：每个任务/步骤是否有 cmd/exit/输出摘要；`confirmation.at` 是否晚于 dry-run mtime；
   最终 `drawing_hash` 与 `confirmation.drawing_hash` 是否一致。
6. **新引入的 P0/P1/P2**：断言变弱、scope 漂移、交付物归属错、`@7` 假绿、页首/正文/机器块矛盾。

## 输出

- 第一行 `CONCLUSION: pass` / `pass-with-notes` / `fail`；
- 然后 `FINDINGS: N`；
- 每条 finding 用表格：`severity | id | path:line | 证据 | 为什么 | 怎么修`；severity 只用 P0/P1/P2/P3；
- 没有 finding 就写 `FINDINGS: 0`，不要凑数；
- `NOTES:` 可写非阻断说明。

不要运行 `unittest` / `pytest` / 任何写盘命令；不要用 Git；只读文件、`--help` 与文本检索。
