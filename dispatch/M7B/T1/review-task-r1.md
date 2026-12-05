# M7B T1 只读评审（r1）

你是只读评审者。仓库 `F:\codist`。**不要修改文件、不要写 Git、不要运行全量测试套件**（会与督导抢锁/挂死）。只审 T1 代码与证据是否可进入下一轮。

## 输入

- 设计：`docs/M7B-IMPACT-ALIGNMENT-DESIGN.md` §2.3、§3 T1、§4、§5
- 合同：`dispatch/M7B/T1/prompt.md`
- 回执：`dispatch/M7B/T1/draft-report.md`（缺失记 P1）
- 证据：`dispatch/M7B/T1/run/*.out`
- 代码 diff：`git diff -- src/codist docs/DRAWING-CODES.md docs/capability-baseline.json tests/test_code_capability_trace.py` + 新文件 `src/codist/debt_due.py`、`tests/test_gate_decoupling.py`
- 当前工作树里 T0 的 `prd/PRD-0001.md` / `arch/ARCH-0001.md` 是**未注册草稿**；`arch check` 因 `PRD rev35` 未注册而 exit 2 是已知前置失败，不要把它算成 T1 代码失败；但必须核对 T1 是否借这个失败掩盖自己的真实失败。

## 必审

1. **写集/禁区**：T1 是否只改 T1 写集；有没有碰 `prd/arch/drawings/ledger/reviews/REGISTRY`/`closure_model.py`/`review_debt.py`/`next*.py`/Git；有没有把 T0 草稿当已注册。
2. **OTHER_CODES 迁移**：`codes.py` 是否真的承接；`drawing_codes.py` 是否净增 ≤0；`terminal_rows`/`docs/DRAWING-CODES.md` 逐字同步；`KNOWN_REJECT_CODES` 不因迁移改变。
3. **`debt_due`**：`M<N>[A-Z]?@YYYY-MM-DD`（含 `M7B`）解析；整数拒绝码；三张 ARCH 侧表只改绑 `arch_rev` 的；`closure.py` 经 `plan_inputs` 读三表 + `RUN-DEBT` malformed/expired；四张硬日期表未改。
4. **`legacy_schema`**：`@7` 顶层、父快照注入、逐字节比对、`rev1` 禁用、篡改码正确；domain 不读盘。
5. **`allow_planned_on_disk`**：默认严格；只有 CLI `arch check` 放宽；`arch register`/closure 严格；`W_ARCH_PLANNED_MATERIALIZED` 只在已登记 planned + target_state。
6. **测试真实性**：`tests/test_gate_decoupling.py` 是否用真实 CLI/临时根，是否覆盖设计列出的正反例；有没有 `--no-strict`、mock 判定、只比退出码、把未来错误码写成当前码；full-suite 证据（若有）是否真实。
7. **行数/架构**：§2.3 零余量文件净增 ≤0；新模块层级/依赖方向；`arch check` 唯一失败是否只是 T0 未注册；`doctor` 0 是否真实。
8. **P0/P1/P2/P3**：逐条 `file:line` + 最小修法。没有则写 `P0=0 P1=0 P2=n P3=n`。

只写最终评审答案；不要写“建议重构”这类无落点意见。
