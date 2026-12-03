# DRW-0056/T02 收尾修复：关闭 R9 的 3 条 P1（+ P2 尽力）

只改 0056/T02 写集：`src/codist/doc_review.py`、`review_model.py`、`milestones.py`、`review_checks.py`、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`。不要碰 `review*.py` 其它文件、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`，也不要碰 0058 的 `closure*`/`gate_pairing*`/`ledger_store.py`/`evidence_waiver.py`。

## 必读

`dispatch/DRW-0056/T02/astra-r9.md` 的 3 条 P1 与 6 条 P2；当前代码与 `tests/test_doc_review_run.py`。

## P1（必须关闭）

1. **跨项引文归属**：`_norm_evidence` 只在整块序列化文本里找短句；rev1 的 `REQ-01`/`REQ-02` 含同一短句时，改 `REQ-02` 的 rev2 会被跳过，rev3 可把 `REQ-01` 记为 `inherited`。按原始引文位置绑定到摘要实际覆盖的字段/对象；位置无法证明时保持 `unverifiable`，不得跨项继承。
2. **生成端 vs 历史端正文变化例外**：rev1 有 `covered/clear` 引文，rev2 只有注册归档、无评审包，rev3 改该正文并派 `current`；历史端 `prev_an is None` 把合法 rev3 判 stale。保留生成时实际采用的前报引用/中间节点，让历史端用同一来源复算正文变化例外，同时保留非 `clear` 前项拒绝。
3. **空里程碑计划**：候选 `milestones=[]` 在 `removed` 非空、`target_mids` 空时直接 `provable=True`。进入纯删除分支前拒绝空计划，并核实被移除的需求已退出候选 PRD 或有新归属；合法删除独立 M3 的断言保留。

## P2（能顺手关就关，不能则记 note）

较早 pin 原因归类、里程碑行形状在首次消费前校验、Windows 大小写别名、无包节点确认冲突优先、旧题面嵌套 candidates 键序、项摘要每节点一次/引文切片定位、旧包固定题面。

## 约束与自证

- 行数上限：`doc_review ≤400`、`review_model ≤616`、`milestones ≤948`、`review_checks ≤1817`。**如果 3 条 P1 在行限内放不下，不要超行**；写 `blocked-r9.md`，给出每条所需行数、卡点与最小拆分（可建议新增模块但需图纸 amend）。
- 测试：`tests.test_doc_review_run` 全绿（保留 8 个原方法名 + 7 条调查测试）；关联回归 159 项；`git diff --check` 0。
- 自评审：`scripts/review.py --prompt-file dispatch/DRW-0056/T02/review-task-r10.md --out dispatch/DRW-0056/T02/astra-r10.md --model gpt-6.2-astra --effort high --timeout 2400`；`pass` 前只写 `blocked-r9.md`，pass 后写 `report-r9.md`（`STATUS: done`）。
- 不 commit、不改图纸/账本/PRD/ARCH/reviews。
