# DRW-0064/T01 方案 A 草稿独立审计

角色：独立只读调查 worker。首选通道由督导启动：agy / Carbon / high。你不是施工 worker，不是 reviewer，不派工、不受理、不写 Git、不改代码或测试、不改账本/注册表/图纸/正式报告。

## 背景

- 当前任务：DRW-0064/T01 rev3，REQ-210 / AC-236。第二次调查 `dispatch/M10/investigation-t01-repair-recurrence.md` 判 NO-GO，督导裁决见 `dispatch/DRW-0064/T01/adjudication-post-investigation.md`，只允许一次有界方案 A 结构补救。
- 方案 A 派工 `D-4bf49b8f6791464a98b7e20f3dd19923`，run `6bf3dec657394612a55055a2d0d5311d` 已结束，terminal=`propose_pending`。
- 已实现草稿：`classify_suffix`、`Ledger.gate_view`、统一 `_verify_no_drift_check`、源点/写入口登记与部分矩阵测试。C-02–C-05、C-07、C-08、arch check 通过；D-3 四组仍精确匹配 38 项。
- C-06 的 90 个测试方法中只有一个子用例失败：`tests.test_supervisor_resume.Resume.test_no_drift_check_allows_filtered_non_contiguous_subsequence_and_rejects_gap_drift` 的 `gap_open_risk_note_rejected_and_closed_risk_note_allowed`。旧断言在屏障前截止点写入隐藏 `note.closed` 后立即要求放行；当前实现按裁决要求隐藏事实不能解阻，屏障可见后才放行。
- worker 同时报告：`test_write_paths_share_gate_view_invariants` 目前只直接验证 `Ledger.gate_view`，尚未覆盖调查 §8.1 列出的全部生产写入口 × 四种时序。

## 只读调查问题

1. **C-06 契约裁决**：核对 AC-236、r5/r6 裁决、D-1–D-3 与当前生产实现，判断该失败是旧测试断言冲突还是生产回归。若应迁移测试，给出最小精确改法：同一夹具保留较早/较晚两个观测点，较早证明隐藏风险关闭不能解阻且账本/HEAD 零追加，较晚证明关闭可见后成功追加一次；不得删 case、skip 或弱化其它断言。确认 `tests/test_supervisor_resume.py` 已在 DRW-0064/T01 注册写集内。
2. **矩阵缺口清单**：逐项对照调查 §8.1 的入口清单与 `tests/test_ledger_time_view.py` 的 `_LEDGER_WRITE_SITES`，列出现有矩阵真正覆盖的入口、未覆盖的入口、四种时序各自缺失的断言。给出一个有界、可执行的表驱动测试设计，确保每个登记写入口至少覆盖：生效后墙钟回拨、生效前历史屏障、同一截止点重入、锁外准备期间另一写者推进账本头；每格验证锁内读钟至多一次、门时等于盖章、拒绝零追加、重入零追加且不重复跑门禁。
3. **生产草稿审计**：检查 `src/codist/ledger_time_view.py`、`ledger_store.py`、`supervisor_wake.py`、`supervisor_reconcile.py`、`supervisor_recovery_projection.py`、`dispatch.py` 及本轮改动文件，找出任何明确的契约违反、隐藏事实解阻、同键重入误判、门时/盖章分裂或新增回归。每个结论给 `file:line` 与可复现的最小探针建议；没有证据不要猜测。
4. **GO / NO-GO**：判断当前草稿是否只需一次有界补齐修复即可进入全绿复验，还是存在需要扩大结构修改的根因。给出完成前必须满足的封闭清单，以及哪些改动严格禁止（AC、C-01–C-08 命令/退出码、禁改路径、D-3 的 38 项封闭集、只跑一次官方 HostReview 的止损安排均不变）。

## 方法与边界

- 只读当前工作树与 `run/workers/6bf3dec657394612a55055a2d0d5311d` 的证据目录；本通道仅提供 Read/Glob/Grep，不能执行命令时明确标注「未执行探针」，不得把静态走读写成实测。不跑全量 `unittest discover`，不写仓库文件，不写 Git，不触发宿主评审。
- 区分「已证实」「高概率推断」「待验证假设」；先证据后结论。
- 不提出改 PRD/ARCH/图纸机器块，不建议缩范围、豁免 P2、删 finding 或放宽校验器。
- 报告只通过最终回复返回，由督导启动器落盘。结构：结论 → 证据 → C-06 裁决建议 → 矩阵缺口与补齐设计 → 生产风险 → GO/NO-GO 与封闭清单。
