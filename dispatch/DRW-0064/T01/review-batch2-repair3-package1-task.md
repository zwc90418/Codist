# DRW-0064/T01 Batch 2 Repair 3 包一独立只读复审

你是独立 reviewer。只读审查当前工作树，不修改任何文件、不写 Git、不运行测试套件、不请求 HostReview、不派工。最终报告由评审桥写入指定输出文件。

## 审查范围

仅审查 Batch 2 第三次修复包一 R-25 及附加裁决的旧测契约对齐：

- `src/codist/projection_publication.py`
- `src/codist/drawing_archive.py`
- `src/codist/plan_inputs.py`
- `src/codist/prd_registry.py`
- `src/codist/arch_snapshot.py`
- `src/codist/arch_register.py`
- `src/codist/drawing.py`
- `src/codist/drawing_registry.py`
- `tests/test_projection_publication.py`
- `tests/test_registration_write_tx.py`
- `tests/test_prd_register.py` 的 `test_missing_ledger_event_is_rebuilt` 及直接导入
- `dispatch/DRW-0064/T01/receipt.md` 第二十一、二十二节

R-26（legacy/债表单次取证、多绑定、激活有效时间、历史快照消费、提交边 spy）明确属于后续包，不在本包范围；除非 R-25 新代码直接引入或恶化该问题，否则不要作为本包 finding。

## 必读

- `dispatch/DRW-0064/T01/adjudication-root-convergence-batch2-repair3-publication.md`
- `dispatch/DRW-0064/T01/adjudication-root-convergence-batch2-repair3-publication-addendum1.md`
- `run/t01-supervisor-verify-batch2-repair3-20261210/final-verification.json`
- `run/t01-supervisor-verify-batch2-repair3-20261210/supervisor-findings.md`
- `run/workers/138d4e67702d42c3b8672549e9ffb492/blocked.md`
- `run/workers/530222ebddbb461293a456a39d5b56be/blocked.md`
- `dispatch/DRW-0064/T01/receipt.md` 第二十一、二十二节
- 当前活动图纸 `drawings/DRW-0064.md` 与 `task_guidance.md` 的相关约束

## 重点判定

1. `L/W/P/C/Q/N` 语义是否严格成立；`P` 的有效时间是否被错误加入 `C`；隐藏/延期/冲突是否零投影、零发布记录。
2. 四类发布器与 ARCH/drawing 显式 rebuild 是否统一进入同一稳定跨进程锁；锁域是否依赖 TEMP；是否存在锁顺序死锁或锁外算字节。
3. `prepared → 目标原子替换 → committed` 是否覆盖每个目标断点；崩溃恢复是否幂等；损坏记录、错链、错对象、伪造 caller、快照篡改是否 fail-closed。
4. 首次迁移唯一引导、A→B→A、末行丢失、投影损坏、投影与记录同时丢失且回拨是否正确区分。
5. 两写者颠倒 Phase C、同 cutoff 多事件、严格未来后缀、旧调用是否不会回归或泄漏。
6. 附加裁决旧测是否真正证明错链拒却、可疑字节保留与显式清理后的合法重建；是否弱化生产错链防线。
7. 是否引入未批准持久路径、事件类型、ARCH pin 变化、越层/时钟/棘轮/隐藏事实问题；是否混入 R-26 或 Batch 3。
8. 证据是否支持结论；不得把 worker 自述当作事实，至少对关键结论给出 `file:line` 或证据文件依据。

## 输出格式

结论先行：`pass` 或 `fail`；列出 P0/P1/P2 数量。每条 finding 给严重度、标题、`file:line`、可复现触发条件、实际/期望行为、影响与最小修复建议。若无 P0/P1，明确写“P0=0, P1=0”。不要只复述实现；要主动寻找反例和未封闭边界。
