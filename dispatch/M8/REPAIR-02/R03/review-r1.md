**结论：fail。** 夹具的增量、排序和集合覆盖均通过，但 33 条新增码中有 4 条存在不能靠修改当前候选输入解除的实际触发路径。`454 True [] []` 证明没有漏码或多码，不证明每个码都分对了类。

**分级问题：P0 0 项（无）；P1 4 项；P2 0 项（无）。**

| 级别 | 夹具位置 | 问题与源码依据 |
|---|---|---|
| P1 | `tests/fixtures/emitted-codes.json:6` · `BLOCK_WORKER_CONTEXT` | 已确认里程碑计划的 pin 过期时，worker 明确要求**重新确认计划**，而不是修改派工输入；另有已注册 PRD 与 pin 不符的分支。它不像 `BLOCK_ROUTE_MISMATCH` 那样只需按现有路由重派。见 `src/codist/worker.py:47`、`src/codist/worker.py:127`。 |
| P1 | `tests/fixtures/emitted-codes.json:7` · `BLOCK_WORKER_DENYLIST` | `--run-dir` 选错确实可改输入，但同一码也用于**执行后发现受保护文件发生变化**，并将该轮标为失败。改下一次派工输入不能恢复已变更的账本或注册表。见 `src/codist/worker.py:252`、`src/codist/worker.py:329`、`src/codist/worker.py:349`。 |
| P1 | `tests/fixtures/emitted-codes.json:110` · `E_CONFIG_WRITE_CONFLICT` | `os.replace` **已完成**，随后目录身份复核失败才抛此码；配置 CLI 也显式处理该异常。应先核查原目录与当前目录的实际写入结果，而非修改配置值后盲目重试。这是运行环境冲突，不是候选配置校验失败。见 `src/codist/agents_config.py:371`、`src/codist/config.py:97`。 |
| P1 | `tests/fixtures/emitted-codes.json:187` · `E_LEDGER_VIEW` | `ledger view` 在单独处理输入错误后，用此码兜底 `OSError` 和 `ValueError`。具体反例是**已注册图纸无法通过真实性核验**：投影读取的是既有注册事实，恢复对象是注册制品，而非本次候选输入；与 `CORRUPT_ENV` 中的 `E_REGISTRY_ARTIFACT` 更接近。见 `src/codist/ledger.py:49`、`src/codist/ledger_view.py:63`、`tests/gate_remedies.py:645`。 |

**四项核验**

1. **只增不删、零改序、元信息与行尾：通过。** 相对 `HEAD`，`git diff --numstat` 为 **33 增、0 删**，新增行全部位于 `codes`。数组 **363 → 396**；从新数组滤出旧码，得到的序列与原 363 项完全一致。全数组逐对严格升序，无重复；`schema`、`note` 原文未动，索引和工作树均为 LF。与 prompt §2 的唯一差异是多出 `BLOCK_WORKER_DENYLIST`：源码确有此码，§2 漏列；33 条总数也与 `3878d87` 的记录一致。
2. **三分类语义：不通过。** Worker 族 **0/2**、配置与投影族 **0/2** 可无条件归入 `EDIT_CANDIDATE`，反例见上表。其余 **29 条**归类合理：预检族 **4/4** 针对候选 prompt 的机器头、测试引用、声明写集或非阻塞提示（`src/codist/next.py:519`）；评审报告族 **17/17** 可通过修正受审改动、补正或重新生成绑定报告解决，与既有 `E_REVIEW_*` 同类（`src/codist/codes.py:124`）；架构 Rubric 族 **8/8** 针对候选架构方案或透镜作答，与既有 `E_RUBRIC_ARCH_CANDIDATE_UNJUDGED` 同类（`src/codist/arch_rubric.py:13`）。
3. **完备性与不相交：通过。** 独立读取两张分类表和 JSON 夹具，计数为 **31 / 27 / 396**，三个两两交集均为 **0**，并集 **454**。AST 全集等式由已有 `evidence.log` 的 `454 True [] []` 佐证；本次未运行 unittest 或测试套件。
4. **写集与禁写集：可见差异通过。** 暂存区为空；相对 `HEAD` 唯一已跟踪改动是 `tests/fixtures/emitted-codes.json`，所列禁写路径未见改动。工作区另有任务目录外的未跟踪派工文件，单凭当前 `git status` 不能归因于 R03，也不能据此断言整个工作区只有 R03 文件。

**建议退回督导裁定这 4 条的恢复分类。** 其中两个 Worker 码复用了不同恢复路径，不宜仅按码名前缀归类。现订单只准追加夹具，不应由 worker 越权修改分类表或源码。