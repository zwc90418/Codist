# DRW-0064/T01：锁内单调有效时间与单一可见账本

你是本仓施工 worker。本班职责：实现 REQ-210 / AC-236，原子交付生产写者、九类消费者、AST 单一所有者与恢复不变性。你不是验收者，不写 Git，不派工，不冒充评审。

## 三轴与权威

- `worker_type=code`、`artifact_kind=code`、`stage=dispatch`、`task_kind=build`。
- 权威：`prd/PRD-0001.md` rev53 的 REQ-210/AC-236；`arch/ARCH-0001.md` rev75；plan rev42；`drawings/DRW-0064.md` rev3。
- 生效点已是真实账本 seq 1898 的 `drawing.activated(DRW-0064 rev1)`；seq 1897 已把 DRW-0063/T01 superseded 给本任务。不得改写历史事件。
- 设计裁定：`dispatch/M10/design-m10c-foundation.md`。独立调查：`dispatch/M10/investigation-m10c-foundation-surface.md`（只作建议，按设计裁定执行）。

## 必读

- `AGENTS.md`、`docs/roles/WORKER.md`、`skills/codist-flow/SKILL.md`。
- `drawings/DRW-0064.md` 的 T01、`docs/DRAWING-CODES.md` 相关小节。
- `src/codist/ledger_store.py`、`src/codist/ledger_core.py`、`src/codist/supervisor_recovery_projection.py`、`src/codist/supervisor_authority.py`、`src/codist/next.py`、`src/codist/doctor.py`、`src/codist/worker.py`。
- 调查 §3–§5 的写者、九消费者、AST 与恢复不变性表。

## 要做的事

1. **新建纯域 `src/codist/ledger_time_view.py`（≤400 行）**：
   - 提供带时区解析、UTC 毫秒格式、生效点 seq、前缀最大有效时间、写者算时、连续可见前缀、窗口谓词、历史/未来异常诊断。
   - `visible_prefix(events,t)` 按 seq 计算 `eff(i)=max(at(1..i))`，返回满足 `eff(i)<=t` 的最长连续 `[1..k]`；等时可见。
   - 零 IO、零墙钟、零 `Path`；不留 `force`、环境变量或测试开关后门。
2. **改生产写者 `ledger_store.py` 及必要写链**：
   - 注入零参时钟对象，方法名不得使用 `.now/.today/.time`。
   - 同一持锁事务先重读验证前驱与 CAS，再最多读钟一次；`effective_at=max(clock_read,previous_max_at)` 同时用于时间门和盖章。
   - 生效点后拒绝任何外部显式字符串 `at`，`E_FIELD_OUT_OF_RANGE` 且零追加；仅允许锁内私有会话令牌在同锁多事件事务复用，令牌不可跨锁/跨事务/由调用方构造。
   - 首次 DRW-0064 `drawing.activated` 是边界事件，可按边界前语义写入；其后所有生产写链立即适用新规则。
   - 注册、激活、授权、派工、裁决、收口、恢复等调用方不得继续传外生 `at`；遗漏一条即未完成。
   - REQ-87 CAS、轮换、HEAD、哈希链与历史事件原文不变。
3. **迁移九类消费者**：supervisor、doctor、worker、next、judge、handover、authority、resume、恢复投影逐一经过 `ledger_time_view.visible_prefix`。辅助时间比较点按调查 §4.2 一并委托；doctor 保留历史逆序与外部未来告警。
4. **AST 单一所有者门**：生产 `src/codist/*.py` 除 `ledger_time_view.py` 外，不得直接比较事件 `at`/`expires_at` 与时钟；测试须有正反例，不误杀 `time.monotonic()` 与纯日历 `date` 比较。
5. **根治 DRW-0063 F-01**：恢复投影先切连续可见前缀，再折叠因果；删除 `_timed_events` 与 `task_exclusions` 时钟膨胀，`commit_time` 不得越过 `observed_at`。保留裸短标识兼容，不得拒绝裸激活替代修复。
6. **补 DRW-0063 F-02**：冷启动用例必须断言首次退出码与 in_flight，不能只检查账本没有 ended/reconciled。
7. **补齐 rev2 三条写链**：
   - `src/codist/worker_budget.py`：把 `dispatch.started.at` 的 ISO 解析与时钟比较委托 `ledger_time_view`；保留 60 秒边界、时区硬检与纯单调秒表例外，C-04 增加正反例。
   - `src/codist/review_debt.py`：生效后不得再向 `Ledger.append` 透传外生 `at`；保留生效前兼容、债务表恢复绑定与幂等，C-08 增加真实写链反例。
   - 新建 `scripts/ledger_task_event.py`：从旧 dispatch helper 迁移，`--at` 改为可选；生效后由锁内写者盖章，生效前保留原参数兼容；dry-run 不写账本。旧 `dispatch/M9/ledger_task_event.py` 保留为历史，不再修改或作为生效后入口。T02 后续再在新脚本增加显式谱系承接参数，本轮不提前实现谱系逻辑。

## 写集口径

以 `drawings/DRW-0064.md` 机器块 T01 的 `declarations.writes` 53 条路径为影响面基线；声明写集不是允许列表，只有图级 `forbidden` 与通用受保护路径是硬边界。实际写集超出声明时，在 report 实名说明理由并更新实际写集证据，不得借此绕过 scope、权限或架构门。重点包括：

- 新建：`src/codist/ledger_time_view.py`、`tests/test_ledger_time_view.py`。
- 写者/写链：`ledger_store.py`、`_ledger_recover.py`、`ledger_core.py`、`ledger_codes.py`、`registration_transaction.py`、`drawing_rituals.py`、`activation.py`、`grant.py`、`arch_headroom.py`、`arch_ratchet.py`、`evidence_waiver.py`、`closure.py`、`closure_debt.py`、`drawing.py`、`drawing_relations.py`、`dispatch.py`、`submit.py`、`prd.py`、`review.py`、`review_inputs.py`、`review_debt.py`、`worker_runtime.py`、`supervisor*.py` 中声明者、`gate_adjudication.py`、`flow_model.py`、`scripts/ledger_task_event.py`。
- 九消费者：`ledger_query.py`、`ledger_view.py`、`supervisor_recovery_projection.py`、`supervisor_resume.py`、`supervisor_authority.py`、`supervisor_handover.py`、`supervisor_judge.py`、`supervisor_converge.py`、`supervisor_queue.py`、`supervisor_brief.py`、`supervisor_preview.py`、`supervisor_reconcile.py`、`doctor.py`、`worker.py`、`worker_budget.py`、`next.py`、`deferred_resume.py`。
- 测试：`tests/test_ledger_time_view.py`、`tests/test_supervisor_recovery_boundaries.py`、`tests/test_supervisor_recovery_projection.py`、`tests/test_supervisor_resume.py`、`tests/test_m10_rituals.py`。

除本任务 `dispatch/DRW-0064/T01/**` 的证据/报告外，不写 `dispatch/**`；旧 dispatch helper 只作历史参考，不得修改。不写 `ledger/**`、`prd/**`、`arch/**`、`drawings/**`、`reviews/**`、`run/**`、`.git/**`、`.codist/**`、`clock.py`、`arch_clock.py`、`arch_cas.py`、`channel_adapter.py`、`process_tree.py`。

## 预算

- 新模块 ≤400 行、单函数 ≤150 行；测试文件无 400 行硬顶。
- 已封顶文件净增 ≤0；仅 `ledger_store.py`（422/423）与 `flow_model.py`（413/413）在确有必要时可由督导按 M10C 棘轮逐例批准。不得塞多语句、删断言、改判据或加 skip/expectedFailure 换绿。
- 不新增事件类型，不改历史账本，不删除 AC-236 case。

## 证据命令

使用 `{python}`（本机为 `py -X utf8`），设置 `PYTHONPATH=src;.`、`PYTHONDONTWRITEBYTECODE=1`。每条命令原始 stdout/stderr 落 `dispatch/DRW-0064/T01/run/<编号>-<slug>.out`，并追加 `run/gates.log`。

1. **C-01 red**：先写 `tests.test_ledger_time_view.LedgerTimeView.test_writer_stamps_monotonic_time` 与 `test_explicit_at_rejected_after_activation`、`test_clock_regression_uses_previous_max`，在实现前跑 `test_writer_stamps_monotonic_time`，必须 exit 1 且失败点是断言，不是导入错误。
2. **C-02**：`{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_writer_stamps_monotonic_time` → exit 0。必须证明假时钟锁内恰读一次、10:00/10:02/10:01 到期授权拒绝且零追加、成功盖章 10:02、CAS 不弱。
3. **C-03**：`{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_historical_inversions_use_prefix_max` → exit 0。历史原文不改。
4. **C-04**：`{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_single_time_comparison_owner` → exit 0。九消费者逐一经唯一模块，`worker_budget` 的 10:00:59/10:01:00 边界保持，AST 零越界，doctor 告警保留。
5. **C-05**：`{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_all_recovery_paths_share_visible_prefix` → exit 0。`10:01->[1]`、`10:02->[1,2,3]`，冷启/常驻/裁决同前缀，活动图/当前任务/已受理集合/收口摘要逐字节不变，DRW-0063 F-01 不再复现。
6. **C-06**：`{python} -m unittest tests.test_supervisor_recovery_projection tests.test_supervisor_recovery_boundaries tests.test_supervisor_resume` → exit 0。
7. **C-07**：`{python} -m unittest tests.test_ledger_time_view` → exit 0。
8. **C-08**：`{python} -m unittest tests.test_m10_rituals tests.test_ledger_time_view` → exit 0；覆盖 `review_debt` 与新 `scripts/ledger_task_event.py` 的生效前兼容、生效后拒绝外生 at、锁内盖章与零旁路。

不要跑全量 `unittest discover`，不要启动 nested codex/agy 自评审；宿主会按 `.codist/agents.json` 执行官方 HostReview，督导负责独立复核与更广门禁。

## 回执

- 写 `dispatch/DRW-0064/T01/receipt.md`：逐文件改动、对应实现 file:line、C-01..C-08 命令/退出码/输出 SHA-256、行数、未碰路径、明确“没 Git”。
- 写 `dispatch/DRW-0064/T01/report.md`，首行 `STATUS: done`；列 C-01 red 与 C-02..C-08 green，引用真实输出文件。若卡住只写 `blocked.md`（首行 `STATUS: blocked`），点名卡点、已试证据与需要督导裁决的事项，不写 done。
- 不写正式评审报告，不改 `reviews/**`。独立评审由督导在 worker 收尾后执行。
