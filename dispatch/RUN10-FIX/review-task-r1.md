# 只读评审：RUN10-FIX 教学门绑定真实运行记录

你是独立只读评审者。只审本轮改动与证据；不改文件、不跑测试套件、不执行会写仓库的 codist 命令。
工作区 `F:\codist`，基线 HEAD `565fa81`。

## 先读

- `dispatch/RUN10-FIX/prompt.md`（本轮合同）
- `dispatch/RUN10-FIX/report.md`、`dispatch/RUN10-FIX/receipt.md`
- `git diff`（工作树）与 `git status --short`
- `src/codist/teaching.py`
- `tests/test_worker_contract.py` 的 `Teaching` 类
- `tests/fixtures/worker/teaching/**`
- `docs/WORKER.md` 的 `## Teaching` 段
- `docs/DISPATCH-TEMPLATE.md` 的“里程碑收口”条

## 必答（逐条给 file:line 或命令输出）

1. **旧形状必拒**：只有 `rerun{run_id,wall_hits,baseline}`、没有 `record` 的教学材料，现在是否必被拒绝？给出代码路径与对应测试。
2. **记录绑定**：`record{path,sha256}` 是否真的按文件字节重算？绝对路径、盘符、反斜杠、`..`、指向 root 外、文件不存在、JSON 坏、sha 不符，是否都拒绝？
3. **记录自洽**：schema `codist/run-baseline@2` 的必填字段、未知键、`run_id` 一致、`at` 时区/不得晚于 now、`gate_nonzero <= gate_calls`、`first_round` 求和、`outcome` 闭集，是否都成立？
4. **产物与评审**：`outcome=registered` 时 `drawing`/`review` 是否必需；`p0/p1` 是否必须为 0；`drawing` 的 id/revision/hash/计数是否校验？
5. **evidence**：是否至少 2 条、路径互不相同、相对 root、存在、sha256 逐个重算？
6. **wall_hits 定义**：是否严格等于记录的 `gate_nonzero`？`docs/WORKER.md` / `docs/DISPATCH-TEMPLATE.md` 是否写清“撞墙次数 = 非零门禁调用数”？
6b. **是否仍是自报**：`gate_calls` / `gate_nonzero` 是从 evidence 里的 `gates.log` 复算，还是只信记录里的数字？如果是自报，评估：一份自洽的假记录 + 假日志是否仍能过门？这够不够防止再次出现 RUN10 形状记录？
7. **没有误伤**：`milestone < M7` 是否仍直接放行；`baseline` / `previous_run` / `previous_hits` 的旧规则是否保持（M7 必须 baseline=true，M8 起必须 false 且带 previous）？
8. **没有为过门放宽**：是否改了 `docs/teaching/M7.json` 或 `dispatch/C10-M7/RUN10.json`？是否为了让真实根 M7 变绿而弱化任何检查？（真实根 M7 因旧材料缺 `record` 而红是**预期**，报告里应如实写明。）
9. **测试质量**：正例与反例是否都覆盖；有没有把断言写成“只要报错就行”而不核对路径/码；有没有删旧断言。
10. **范围**：`git status --short` 是否只有允许的 6 类文件（`src/codist/teaching.py`、`tests/test_worker_contract.py`、`tests/fixtures/worker/teaching/**`、`docs/WORKER.md`、`docs/DISPATCH-TEMPLATE.md`、`dispatch/RUN10-FIX/**`）？

## 结论

给 `P0/P1/P2/P3` 计数 + `pass` / `fail`。每条问题写清：级别、file:line、为什么是问题、最小修法。
P0/P1/P2 必须修完再复审；P3 记录即可。
