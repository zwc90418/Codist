# DRW-0064/T01 rev3：根治实施 Batch 2（注册、授权与快照）

本班职责：只迁移 Batch 2 的注册公共底座、四类注册生产者、低层授权/收据子门与快照/投影恢复，完成离线证据。你不是验收者，不写 Git，不派工，不请求 HostReview，不提前迁移其它生命周期入口，不自动推进 Batch 3 或 T02。

## 当前轮次：Batch 2 第三次修复包一修正（R-27–R-32）

- 包一独立复审 `fail`，P0=0、P1=6、P2=0。当前只执行 `adjudication-root-convergence-batch2-repair3-publication-repair1.md` 的六项有界修正；不得处理后续包 R-26。
- 必修：drawing 共享端点目标完整性（R-27）、prepared/committed 清单先按旧端点校验（R-28）、ARCH 两入口统一目标构建器（R-29）、锁根不依赖可覆盖环境变量（R-30）、双失同 cutoff 旧调用 fail-closed（R-31）、注入验链回调消除生产依赖环（R-32）。
- 允许新增 `src/codist/projection_lock.py`（≤200 行，稳定锁域，临时映射 `drawing/io/planned`）；其余生产写集与行数上限见修正裁决。
- 新回归测试优先放入 `tests/test_projection_publication.py`；可更新 `tests/test_registration_write_tx.py`。保留附加裁决已对齐的 PRD 旧测，不得弱化。
- 若本轮仍有 P0/P1 或任一 R-27–R-32 未封闭，立即停止并转只读调查，不得直接开第三轮修补。
- 操作员 2026-12-10T16:17:25+08:00 追加止损：若本轮修正后仍有 P0/P1 或任一 R-27–R-32 未封闭，督导不再派下一轮修复；先保存当前代码、测试、收据和复审证据，按本任务精确文件范围提交并 push 到 `2machine-transfer`，更新 PR #6 并写明未修复 findings、验证结果和停止原因，然后停止本班推进。不得合并 PR，不得继续 R-26/Batch 3–6/T02，不得重启 supervisor。详见 `dispatch/M10/operator-authorizations.md` 同名追加授权。
- 2026-12-10T16:51:55+08:00：督导动态探针已确认 R-33（P1，ARCH committed 同端点一致性篡改仍被接受），止损条件正式触发。本班不再派工或复审；只完成当前代码现状提交、push、PR #6 更新后停止。证据见 `dispatch/DRW-0064/T01/batch2-repair3-package1-repair1-supervisor-findings.md`。
- 完成后必须重跑包一完整矩阵、20 套件、Batch 1、C-02–C-08、架构精确例外、棘轮、规则、diff check、账本校验、保护对象与生产依赖环扫描。回 idle 并发布 `propose_pending`，不写 canonical report、不请求 HostReview、不写 Git、不推进 T02。

## 权威与授权

- 授权：`operator@2026-12-10T02:34:56+08:00:t01-root-convergence-implementation-and-supervision#DRW-0064/T01`。
- milestones 快照授权：`operator@2026-12-10T07:26:13+08:00:t01-batch2-plan-snapshot#DRW-0064/T01`，只批准 `docs/plan.milestones.rev<n>.json`。
- 文件/写集自主授权：`operator@2026-12-10T07:34:03+08:00:t01-file-and-writeset-autonomy#DRW-0064/T01`。
- 活动图纸 rev3；范围仍为 REQ-210 与 AC-236，并按已签根治方案扩张 T01；PRD-0001 rev53、ARCH-0001 rev75、plan rev42。
- 本批裁决、上位裁决、三方最终方案与授权原文见文末只读引用；Batch 1 已完成，R1–R3 不得回归。
- ARCH 一次性例外 seq 2157/2161 只允许 `ledger_write_tx.py` 临时未映射及精确未归层导入事实；不得把 `arch check` 红写绿，不得绕过真实越层、时钟、棘轮或行为门。
- C-01/F-05 历史红证仍缺；本批不得改写 C-01，不得伪造、倒填或把当前绿输出冒充历史证据。

## 必读

1. 本仓角色与流程规则、当前图纸 T01、REQ-210/AC-236 原文。
2. Batch 2 裁决、上位裁决、三方最终方案、Batch 1 验收裁决与当前审查简报。
3. 22 个生产文件、对应测试、现有注册事务与快照/投影实现。
4. Batch 1 中央事务契约与 R1–R3 回归测试。

## 预期写集

### 生产 22 文件

- 核心：`ledger_write_tx.py`、`ledger_store.py`、`ledger_core.py`、`registration_transaction.py`、`prd.py`、`arch_register.py`、`arch_snapshot.py`、`milestones.py`、`drawing.py`、`drawing_rituals.py`。
- 视图/投影：`prd_registry.py`、`drawing_registry.py`、`drawing_archive.py`、`ownership.py`、`plan_inputs.py`、`review_record_gate.py`、`review_checks.py`、`review_store.py`、`doc_snapshot.py`、`arch_evidence.py`、`arch_ratchet.py`、`drawing_relations.py`。
- 本批不改 `ledger_time_view.py`、`review_inputs.py`、`review_model.py`、`prd_registration.py`；若证明必须修改，先停止披露理由。

### 测试

- 新增 `tests/test_registration_write_tx.py`。
- 附加裁决仅允许更新 `tests/test_prd_register.py` 的指定旧测及直接最小夹具。
- 预期更新 `tests/test_ledger_write_tx.py`、`tests/test_ledger_time_view.py`、`tests/test_registration_transaction.py`、`tests/test_arch_ratchet_anchor.py`、`tests/test_document_registration_cutover.py`、`tests/test_drawing_archive.py`、`tests/test_milestones_confirm.py`。
- 其他直接受影响既有测试可在允许范围内更新，须披露理由与实际写集；不得删除或弱化既有断言。

### 新持久路径

只允许 `docs/plan.milestones.rev<n>.json`。不得新增其它持久路径、事件类型或保护目录写入。

## 实现要求

1. 四类注册公共底座改为包装中央 `write_tx`；业务回调只收不可变 `WriteView.visible`，物理尾只用于 CAS/后缀冲突。
2. 迁 `prd.registered`、`prd.resigned`、`arch.registered`、`milestones.confirmed`、`drawing.validated`；`drawing_rituals` 的 `drawing.validated` 提交边同步改走中央门禁。其余生命周期留后续批次。
3. P-08 低层 `Ledger.record_grant/record_waiver` 纳入中央入口；高层 `GrantCli.record` 留 Batch 3，本批不改 `grant.py`。
4. N-01 底层授权/审批改吃显式可见视图；物理全链只保留唯一性/CAS 用途。N-04 重签、N-05 精确豁免按裁决实现。
5. 事件是唯一提交点；PRD 的 revision JSON、ARCH 的 revision MD、drawing 的 revision JSON 与归档文件、milestones 的 revision JSON 为事件前不可变快照；注册表、所有者表与当前 plan 为事件可见后投影。
6. milestones 幂等键 `(PLAN, revision, plan_digest)`，revision 取最新可见事件 +1；完整 plan 事件前原子写入快照，事件可见后原子发布当前 plan。
7. ARCH 注册成功/可见重放后锁外刷新 registry；隐藏/延期不发布；快照丢失/篡改 fail-closed。
8. 固定版本快照同字节复用、异字节拒绝；孤儿不自动删除、不覆盖；临时文件唯一。
9. Phase A 锁外准备候选、快照、receipt/report/exec/shard、全树扫描与 ratchet 测量，记录 `expected_head`；Phase B 锁内只验链、读钟、CAS、可见前件与有界快照 hash；Phase C 锁外仅对可见结果确定性重建投影。
10. 锁内禁止普通文件 IO、全树扫描、子进程、投影应用；必要提交复核只允许有界不可变快照 `stat+SHA-256`，不得重开工作稿。
11. 隐藏/延期 Python 抛 `LedgerBusy`、CLI 4；可见/重放 CLI 0；冲突/拒绝 CLI 2；隐藏事件不得返回成功或发布投影。
12. semantic_match 按裁决 §2.8 精确字段；PRD 与 ARCH 排除签署确认信息，重放不得覆盖首注册快照。
13. PRD 重签在 `prd.py` 专用实现，用 `view.stamp_at` 构造事件，不改封顶 `prd_registration.py`；隐藏不写正文。
14. 保持 Batch 1 R1–R3：谓词输入深只读、隐藏分类先于可见重放、UUIDv7 不读全局墙钟。
15. 不改事件类型、ARCH、图纸、通道配置或校验器；不得分号压缩、删注释、删既有断言、加 skip/expectedFailure 或放宽门禁。

## 证据命令

设置 `PYTHONPATH=src;.`、`PYTHONDONTWRITEBYTECODE=1`，使用 `py -X utf8 -B`。原始 stdout/stderr 落当前运行目录，收据记录命令、退出码与 SHA-256。

必须执行：

- 新增注册事务测试全量；Batch 1 五套件回归；本批直接受影响注册/快照/收据测试全量。
- C-02–C-08 原注册命令。
- `py -X utf8 -B -m codist.arch check <已注册-ARCH-正本> --root .` 与 rev75，如实记录未映射事实和 seq 2157/2161 例外。
- `py -X utf8 -B -m codist.arch_ratchet check --root .`
- `py -X utf8 -B -m codist.rules check`
- `git diff --check`、账本全量校验、行数/LF/单函数/零新增分号/实际写集/受保护对象零漂移审计。

测试必须证明：

1. 五类入口六场景；四类注册同截止重入；同 revision 异内容竞争。
2. PRD、ARCH、milestones、drawing 逐断点崩溃恢复与快照丢失/篡改 fail-closed。
3. P-04 隐藏事实不泄漏；N-01 隐藏授权不批准；N-04 重签；N-05 精确豁免。
4. 旧路/生效边界/公共裸写拒却；AST 登记集=写边集=触发集。
5. 锁内无普通 IO/全树扫描/子进程/投影；封顶文件不超限；Batch 1 R1–R3 不回归。

## 止损与收尾

- 若需新增生产模块、事件类型、未批准持久路径、突破封顶行数、改 ARCH、图纸或通道配置、绕过行为门或出现 override 外门码，立即停止并返回 `propose_pending`。
- 不跑全量 `unittest discover`，不启动 nested codex/agy 自评审。
- 不写 canonical 报告、评审请求/回执、累计 bundle/diff；只写当前运行目录证据、实施收据追加节、`blocked.md` 与 `terminal.json`。
- 完成后立即回 idle。督导复核后再决定是否进入 Batch 3；本批不验收 T01。

## 只读引用

- dispatch/DRW-0064/T01/adjudication-root-convergence-batch2.md
- dispatch/DRW-0064/T01/adjudication-root-convergence-batch2-repair1.md
- dispatch/DRW-0064/T01/adjudication-root-convergence-batch2-repair2.md
- dispatch/DRW-0064/T01/adjudication-root-convergence-batch2-repair3-publication.md
- dispatch/DRW-0064/T01/adjudication-root-convergence-batch2-repair3-publication-addendum1.md
- dispatch/DRW-0064/T01/adjudication-root-convergence-batch2-repair3-publication-repair1.md
- dispatch/DRW-0064/T01/batch2-repair3-package1-independent-review.md
- run/t01-supervisor-verify-batch2-repair3-addendum1-20261210/final-verification.json
- run/t01-supervisor-verify-batch2-repair3-20261210/final-verification.json
- run/t01-supervisor-verify-batch2-repair3-20261210/supervisor-findings.md
- dispatch/M10/investigation-t01-batch2-repair2-convergence.md
- run/t01-supervisor-verify-batch2-repair2-20261210/supervisor-findings.md
- run/t01-supervisor-verify-batch2-repair2-20261210/final-verification.json
- dispatch/DRW-0064/T01/adjudication-root-convergence-batch1-verified.md
- dispatch/DRW-0064/T01/adjudication-root-convergence-batch1-addendum2.md
- dispatch/DRW-0064/T01/adjudication-root-convergence-implementation.md
- dispatch/DRW-0064/T01/review-brief.md
- dispatch/M10/root-convergence-final-plan.md
- dispatch/M10/operator-authorizations.md
- drawings/DRW-0064.md
- prd/PRD-0001.rev53.md
- arch/ARCH-0001.rev75.md
- run/t01-batch2-scope-20261210.md
- run/append_batch1_arch_override.py
- run/append_batch1_arch_override_supplement.py
- run/prompt_budget_probe.py
