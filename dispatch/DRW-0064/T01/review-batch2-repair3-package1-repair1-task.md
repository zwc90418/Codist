# DRW-0064/T01 Batch 2 Repair 3 包一修正（R-27–R-32）独立只读复审

你是独立 reviewer。只读审查当前工作树，不修改任何文件、不写 Git、不运行测试套件、不请求 HostReview、不派工。最终报告由评审桥写入指定输出文件。

## 审查范围

仅审查 R-27–R-32 有界修正及其直接回归：

- `src/codist/projection_lock.py`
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
- `tests/test_prd_register.py` 的既有旧测契约对齐
- `dispatch/DRW-0064/T01/receipt.md` 第二十三节

R-26、Batch 3–6、T02 明确不在本包范围；除非本轮新代码直接引入或恶化该问题，否则不要作为本包 finding。

## 必读

- `dispatch/DRW-0064/T01/adjudication-root-convergence-batch2-repair3-publication-repair1.md`
- `dispatch/DRW-0064/T01/batch2-repair3-package1-independent-review.md`
- `run/workers/7ade5d0b22c245d8adde023b6bf38577/blocked.md`
- `dispatch/DRW-0064/T01/receipt.md` 第二十三节
- `run/t01-supervisor-verify-batch2-repair3-repair1-20261210/test-summary.json`
- `run/t01-supervisor-verify-batch2-repair3-repair1-20261210/evidence-verification.json`
- 当前活动图纸 `drawings/DRW-0064.md` 与 `task_guidance.md` 的相关约束

## 重点判定

1. **R-27**：drawing 共享端点是否只在 REGISTRY、OWNERS、绑定归档完整发布后推进；无记录首次 rebuild、旧 Phase C、缺属主构建器、既有非空 OWNERS 是否存在越权或误拒。
2. **R-28**：prepared/committed 清单是否始终先按旧端点校验；旧 prepared 未完成时能否错误推进新端点；ARCH 同端点是否仍跳过校验；记录篡改与投影损坏是否严格区分。
3. **R-29**：ARCH 普通注册重放与显式 rebuild 是否 truly 共用同一确定性目标构建器；ratchet/orphan 诊断在双向入口切换和隐藏后缀下是否一致。
4. **R-30**：锁根是否完全不受 `LOCALAPPDATA`、`XDG_CACHE_HOME`、`USERPROFILE`、`HOME`、`TEMP/TMP/TMPDIR` 影响；同工作区不同进程环境是否仍互斥；是否存在锁顺序、重入、句柄或清理问题。
5. **R-31**：投影与记录双失且同 cutoff 时，陈旧部分 `W` 是否 fail-closed；覆盖全部相关物理事件的新 `W` 是否仍可重建；唯一引导/歧义分支是否被误改。
6. **R-32**：共享发布模块是否零反向导入 `ledger_store`/`ratchet_inputs`；四类发布器是否都在投影锁内注入只读验链回调；AST 与运行时是否仍存在等价生产依赖环。
7. **R-25 不回归**：`L/W/P/C/Q/N`、前缀有效时间、物理尾 CAS、隐藏/延期零投影、两写者、A→B→A、末行丢失、错链/错对象、全目标断点是否保持。
8. **测试有效性**：新回归是否真实覆盖反例，是否存在按实现写测试、断言弱化、skip/expectedFailure、夹具掩盖或只测主路径。
9. **范围与证据**：是否引入未批准持久路径、事件类型、ARCH pin 变化、越层/时钟/棘轮/隐藏事实问题；是否混入 R-26 或 Batch 3；关键结论必须给 `file:line` 或证据文件依据，不得把 worker 自述当事实。

## 输出格式

结论先行：`pass` 或 `fail`；列出 P0/P1/P2 数量。每条 finding 给严重度、标题、`file:line`、可复现触发条件、实际/期望行为、影响与最小修复建议。若无 P0/P1，明确写“P0=0, P1=0”。不要只复述实现；要主动寻找反例和未封闭边界。
