# DRW-0064/T01 adhoc 时间契约与矩阵补齐：窄范围只读调查

角色：独立只读调查 worker。通道由督导启动：agy / Carbon / high。你不是施工 worker 或 reviewer；不派工、不受理、不写 Git，不改代码、测试、账本、注册表、图纸或正式报告。只通过最终回复返回报告。

## 已证实的背景

- 任务 DRW-0064/T01 rev3，REQ-210 / AC-236。当前方案 A 第二次派工 `D-d780170f9bd3418fbcf6c1bd4a23c6fd` / run `a126774422464d37a4b83613c2dea2d9` 已正式 `dispatch.ended seq=2008`，terminal=`propose_pending`。
- C-01 真实红测保留；C-02–C-08 全绿，C-06=`Ran 90 tests`；D-3 四组精确 28/2/5/3，共 38；arch check、行数、denylist、965 个保护对象指纹通过。
- R-1 风险关闭子用例已按裁决迁移并通过。R-2 的真实生产入口探针发现两个问题：
  1. 生效后写类 adhoc：`_finalize_write_dispatch` 在锁外生成 `end_dt`，用它裁切可见前缀；真正追加 `dispatch.ended` 的写链又取锁内时间。探针观测到前缀截止 10:02，而 ended.at=10:04。
  2. 生效前只读 adhoc：既有契约明确 `requested.at`、`started.at`、`ended.at` 可以分别是请求、启动、完成三个时点；现有测试 `test_legacy_adhoc_start_excludes_probe_and_rejects_probe_rollback` 锁定该行为。r2 矩阵把“门时等于本次追加事件 at”写得过于统一，需要按生效前兼容口径解释。
- 证据：`dispatch/DRW-0064/T01/blocked.md:209`、`run/workers/a126774422464d37a4b83613c2dea2d9/R2-adhoc-write-end.py`、`R2-adhoc-write-end.out`、`R2-adhoc-matrix.py`、`R2-adhoc-matrix.out`、`R2-legacy-contract.out`。
- `src/codist/supervisor_adhoc.py` 已在 `drawings/DRW-0064.md` T01 的 53 条 `declarations.writes` 中；r2 裁决误把调查 §7 的实施清单当成生产修改白名单。无需升图。

## 只读调查问题

1. **最小生产修复**：核对 `src/codist/supervisor_adhoc.py` 的 `_finalize_write_dispatch`、`AdhocDispatcher.dispatch`、`_start_tx` 与 `Ledger.gate_view/write_time`。给出生效后写类 adhoc 的最小定点改法，使最终可见前缀判定与 `dispatch.ended` 追加在同一持锁写事务使用同一有效时间；不得改变崩溃一致性协议或扩大 F/K 缺陷范围。必须考虑 `fin_doc.end_dt` 的结果摘要绑定、重入/延迟收尾、拒绝时零追加。
2. **生效前兼容口径**：明确矩阵应如何表达三个时点，既不破坏 r12 的 `requested/started/ended` 分离契约，又能证明每个事件使用其自身所属门时、没有未来事实解阻或回拨放行。给出精确断言建议。
3. **生效后 request/start 口径**：核对当前 `_start_tx` 中 `req_dt` 与 `start_dt` 的来源，判断生效后二者是否必须同值；若不必同值，说明 AC-236 依据；若必须同值，给出不破坏锁内单次读钟和现有显式 `now` 夹具语义的改法。
4. **完整矩阵可执行设计**：对照 `dispatch/M10/investigation-t01-repair-recurrence.md:450` 的入口清单与 `tests/test_ledger_time_view.py` 现有登记表/测试，指出还缺哪些真实入口行与四列断言。重点评估能否在不改其他生产文件的前提下，用现有夹具、真实生产入口与假 worker/假时钟完成全部行；无法真实驱动的行列精确阻塞，不能用合成占位行。
5. **GO / NO-GO**：给出一次有界补齐修复的封闭验收清单，以及必须保留的旧契约。不要建议改 PRD/ARCH/图纸、缩 AC、豁免 P2、删测试、加 skip/expectedFailure 或放宽校验器。

## 方法与边界

- 只读当前工作树和上述 run 证据。优先直接读取源码、测试与图纸机器块；不要执行写命令，不跑全量 `unittest discover`，不触发宿主评审。
- 每个结论给 `file:line` 或证据路径。区分「已证实」「高概率推断」「待验证假设」；静态走读不得写成实测。
- 报告结构：结论 → 证据 → adhoc 最小改法 → 生效前/后矩阵口径 → 剩余矩阵缺口 → GO/NO-GO 与封闭清单。
