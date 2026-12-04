# toolfix-b9 · R2 复审（只判上轮 4 条 + 无新回归）

只读评审。**不改文件、不跑整包、不写 Git、不碰账本**。允许 `git diff`、读文件、纯内存输入调函数。

## 对象

当前工作树（17 文件 / +340 −233，含未跟踪的新文件 `tests/test_document_registration_cutover.py`，16 用例）。
你上轮 `dispatch/M10/toolfix-b9/carbon-r1.md`：P0=1 / P1=2 / P2=1（L2 已过）。施工报告
`dispatch/M10/toolfix-b9/report-r2.md`；证据 `run/toolfix-b9-r2/`（`mutations.out` 7 条、`c01-c03.out`、`c04.out`、`c05.out`）。

**督导自查**：`test_document_registration_cutover + test_arch_register + test_prd_register_review_gate +
test_drawing_arch_pin + test_drawing_amend + test_drawing_lifecycle + test_prd_registration` **104 OK**；
`test_doc_review_run + test_m6_review + test_review_channel + test_review_model + test_review_run_path +
test_milestones + test_milestones_confirm + test_m8_review_formal_guard` **244 OK**；`arch check` 0；
`drawing check --stage full` pass；`git diff --check` 0；
行数 `drawing.py` 1651/1676、`arch_register.py` 483/489、`prd.py` 804/816、`supervisor.py` 400/400、
`review_record_gate.py` 395/400、`review_inputs.py` 382/400、`supervisor_queue.py` 388/400。

**我另外做的对照（你不需要重做）**：`tests.test_m10_waiver + tests.test_alignment_flow + tests.test_arch_ratchet_anchor`
在 HEAD 基线（`git archive HEAD src`）与当前代码上**完全一致**：`Ran 60` / `FAILED (failures=14, errors=1)`，逐条同名。
所以这些是**既有红**（已记 B18），**不计入本轮回归**。

## 判据闭集（M1–M4）

**M1 上轮 P0 是否真关**：`_commit_registration` 是否已**移除**调用方 `at` 参数；持锁传生效后时点 + 无收据是否得到
`E_REVIEW_RECORD_MISSING` 且**不写快照、不 append `arch.registered`**；两处生产调用（CLI 与督导代签）是否走**同一入口**，
即“取时→判门→append”只有一份实现。确认没有第三条可复用旁路（含夹具开关在生效后是否真的换不来放行）。

**M2 上轮 P1-1 是否真关**：图纸 `register`、`amend --apply`（repair/scope 两种）、督导图纸代签，
是否都在**拿锁后取一次 `moment`** 并把它同时用于最终校验与提交；幂等重放是否沿用**原事件 `at`**。
三条反例（`--now` 取生效前、入账在生效后）是否都拒且账本不变、候选 JSON 不落盘。

**M3 上轮 P1-2 是否真关**：代签路径是否把 `review_at` 传进收据门、**只核一次**；生效后 + 有效收据 + 绑定齐备 → 代签成功（正例），
缺收据 → `BLOCK_CONFIRM_REQUIRED` 且无事件无快照（反例）。

**M4 无新漏 + 交付清单 + 预算**：新增 `supervisor_queue.py` / `drawing_checks.py` / `drawing_rituals.py` 的改动
是否只服务于“同一时点”与“交付清单”，有没有夹带行为变化；`codes.py` 与 `emitted-codes.json` 是否同步、`fix` 可执行；
有没有 `try/except` 吞掉拒绝；行数是否在上限内；禁写集
（`ledger/**`、`**/REGISTRY.json`、`drawings/**`、`arch/ARCH-*`、`prd/**`、`reviews/**`、`OWNERS.json`、`.codist/agents.json`）未动；
新测试文件是否已在交付清单里。抽查 `run/toolfix-b9-r2/mutations.out` 至少 2 条，确认变异改的是**生产代码**。

## 输出

首行 `pass` / `fail`；`P0/P1/P2` 清单（`file:line` + 触发路径 + 影响 + 最小修法）；末尾 `M1`–`M4` 打勾表。
判 `pass` 时明确写：“P0 共用入口关闭（无收据不可入账、无第三条旁路）；图纸三条写路径与代签同一锁内时点；
代签只过一次收据门（正反例均成立）；未见新回归（既有红与 HEAD 一致）；预算与禁写集无问题”。
