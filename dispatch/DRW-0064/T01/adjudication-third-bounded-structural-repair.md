# DRW-0064/T01 第三轮有界结构修复裁决

## 结论

操作员已于 2026-12-09T21:54:07+08:00 选择 A，授权一次有界结构修复。督导批准在 `DRW-0064 / T01` 内实施 codex astra 调查确认的入口可见性契约、F-04 同构写入口、F-06 工作区审计职责迁移与收敛测试矩阵。

本裁决不是受理，不授权 T02、P2 豁免、REQ/AC 实质调整或 ARCH 根本变更。若本轮后再出现 P0/P1、旧项复发或新同类旁路，立即止损；督导须判断是否超出调查 worker 的事实/方案边界，并向操作员说明怀疑方向。

## 授权与证据

- 操作员原话：`选1，这次如果还是不收敛你需要判断情况是否超出了调查worker的判断，如果超出了你告诉我你的怀疑方向`。
- `capability_ref = operator@2026-12-09T21:54:07+08:00:t01-third-bounded-structural-repair#DRW-0064/T01`。
- 调查：`dispatch/M10/investigation-t01-hostreview-r2.md`，SHA-256 `7cd1d3e0573a3098d9683e65b0f74382118cdefc77450ad7c4fefbc5892a6c21`。
- 正式报告：`reviews/D-074999d440734cb1879750ee99ad289c.json`，P0=0/P1=3/P2=3。
- 上一轮 guidance、报告与评审协议已归档到 `review-runs/D-074999d440734cb1879750ee99ad289c/`。

## 修复范围

### F-01：收口重判统一连续可见前缀

- `closure.py` 的准备与锁内重判必须在共同边界固定可见前缀；受理依据、L1 策略、红证绑定、债务到期、裁决/豁免、双栏、closed 与图级汇总只能消费该前缀。
- 物理头只用于快照一致性、CAS 与冲突拒绝，不得用于选择验收策略或债务到期。
- 保留历史 legacy 配对、digest 兼容、合法新证据重判与同截止点精确重放。

### F-02：adhoc 恢复使用一次锁内决策

- 恢复身份绑定确认派发、基线 seq、目标图 ID/rev 与已钉任务。
- 按状态锁 → 账本写锁顺序重读确认身份、观察前缀、门时前缀、物理头、pin/关闭状态与基线后进展。
- 同键激活在观察后缀时只延期，零追加、零回调、零计数；冲突目标拒绝或重规划。
- 账本锁不跨 `refresh/run_wake/run_queue` 回调；跨锁阶段复核头或使用原 `expected_head`。

### F-03：公开与常驻评审登记共享持锁可见视图

- `submit.begin_code_review` 显式验参后取得 `gate_view`；常驻路径复用 `supervisor_wake` 已取得的同锁视图。
- 收据与业务匹配只消费 visible；物理历史只用于同键、冲突与 CAS。
- 隐藏同键不得跳过首次包校验或提前返回 reviewing；不重入账本锁，不再读一次钟。

### F-04：保留显式空 at 的拒绝语义

- 原位修复 `review.py` 的 `_append_event`、`waive` 两个写分支，覆盖 `request` 与有 due 项的 `tick`。
- 地基生效后空串必须拒绝且零追加；省略参数保持可写；地基前合法带偏移时刻继续兼容。

### F-05：证据诚信

- 新增测试证明当前首条门禁退出 0 与历史红证缺失会被正确识别。
- 不得把当前绿输出改名、改退出码、重造 stdout、倒填 mtime 或账本。
- 旧 C-01 原件继续标缺；本轮不声称 F-05 已关闭。原机/可信备份追索与正式证据处置由督导另行处理。

### F-06：工作区审计职责迁移

- 将注册制品保护目标、文件哈希、任务声明/行级写权解析、保护对象指纹及链接判定从 `activation.py` 迁到既有 `scope_drift.py`（ownership/service）。
- `scope_drift.py` 已承载只读 diff 与写权判定，当前 280/400 行，有 120 行余量；由它承接工作区审计不新增模块、不改 ARCH。
- 协调器保留状态机、最终授权裁决与锁内复核；`scope_drift.py` 不得导回协调器或 `supervisor_loop`。
- 链接判定复用 `supervisor_lease.py` 的 stat 谓词，保持 loop 兼容入口。

## 写集与行数预算

优先且默认只写以下 T01 已声明路径：

- `src/codist/closure.py`：1498/1500，本轮净增 ≤0。
- `src/codist/submit.py`：720/720，净增 ≤0。
- `src/codist/supervisor_wake.py`：400/400，净增 0。
- `src/codist/supervisor_adhoc.py`：399/400，净增 ≤0。
- `src/codist/activation.py`：222/400，预计净减 35–65。
- `src/codist/supervisor_lease.py`、`src/codist/supervisor_loop.py`：各 400/400，净增 0。
- `src/codist/review.py`：2069/2090，净增 0。
- `tests/test_ledger_time_view.py`：不限，保留全部既有断言。

授权新增实际写集路径（非禁写，但超出 T01 声明写集，须在收据逐项说明）：

- `src/codist/scope_drift.py`：当前 280/400，预计增至 ≤400；承接 F-06 工作区审计与写权解析。
- 不新增生产模块或测试文件；七项测试全部写入既有 `tests/test_ledger_time_view.py`。

`closure_model.py` 暂不授权修改；若 `closure.py` 无法在净增 ≤0 内完成真实职责收口，worker 必须停止并返回 `propose_pending`，不得塞多语句或删注释凑行数。

## ARCH 与图纸处置

- F-06 改落既有 `scope_drift.py`（ARCH 已映射为 ownership/service），因此**不新增 ARCH revision、不登记新模块、不改 DRW-0064 rev3 的 PRD/ARCH/plan pin**。
- 曾评估新增 `supervisor_adhoc_workspace.py` 并升 ARCH rev77；delta 评审因 rev76 仅有占位、无法继承 REQ-94 而失败。该失败是评审链输入问题，不是代码 finding。候选已归档到 `run/t01-arch-rev77-not-used-20261209.md`，不注册、不激活。
- 选择既有 `scope_drift.py` 的理由：它已是 ownership/service 的写权与 scope 判定权威，当前 280/400 行，迁移后仍可守 400 行；不新增模块即可关闭 R16，且避免 ARCH 文档评审级联。
- `scope_drift.py` 超出 T01 声明写集但不在禁写树，属于操作员第三轮授权下的实际写集扩张；须在 guidance 与收据中说明。
- 若 worker 认为必须升图、新增模块或越过禁写树，立即停止并返回 `propose_pending`。

## 必测矩阵

至少新增并保存真实红/绿证据：

1. `test_closure_cutoff_controls_acceptance_and_due`
2. `test_resume_restore_uses_one_locked_decision`
3. `test_public_and_resident_review_share_receipt_prefix`
4. `test_review_write_cli_preserves_explicit_at`
5. `test_c01_transfer_distinguishes_original_from_rerun`
6. `test_adhoc_workspace_has_one_owner`
7. `test_registered_entrypoints_cover_actual_writes`

保留原 25×4 全部 100 格、`test_f01–test_f06`、`test_r2_f01–test_r2_f04`、五类隐藏事实、九消费者、四项全史回放、单次读钟、CAS 与历史字节不变断言。

## 硬约束与止损

- 先补真实红测并保存原始输出，再改生产；不得删断言、skip/expectedFailure、force 后门、放宽校验器或改写历史账本。
- 不得分号压缩、删注释、并行多语句凑行数；单函数 ≤150 行。
- 不改 PRD、ARCH、图纸机器块、注册表、正式评审报告、`.codist/agents.json` 或 Git。
- 实施 worker 不请求 HostReview，不写 canonical `report.md`、`review-request-*`、`review-result-*`、`code-bundle.json`、`task.diff`。
- 若封顶文件无法守预算、需新增未授权模块、产生反向依赖环、C-01 被要求标 verified、扩大后累计包无法完整送入评审，或授权后复核仍有 P0/P1/同类旁路，立即停止并交督导裁决。

## 后续

实施段核验后，督导重建累计 bundle/diff，办理 ARCH planned→existing，再派一次零改动官方 HostReview。验收仍要求 P0/P1=0、旧六项与 F-01–F-04 不复发、F-04/F-06 有关闭证据；F-05 按真实证据状态单列，不伪造关闭。正式 accepted 后才立即精确提交、push 并更新 PR #6；T02 仍未授权。
