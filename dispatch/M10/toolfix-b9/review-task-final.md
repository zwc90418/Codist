# toolfix-b9 · 收尾评审（r1–r4 整体一次评审，判据 M1–M6）

只读评审。**不改文件、不写 Git、不碰账本**。允许 `git diff`、`git show`、读文件、纯内存调用、跑单个用例。

## 对象

当前工作树相对 HEAD 的全部未提交改动：**90 文件 / +925 −665**（`git diff --stat`）。
其中生产代码 ~15 个文件，其余约 75 个是测试夹具迁移（裸 `append` → `tests/registration_support.fixture_append`）。

设计依据：`dispatch/M10/toolfix-b9/investigation-r4.md`（六节）。
历史外审：`carbon-r1.md`（P0/P1-2/P1-1）、`carbon-r2.md`（P0=1/P1=3/P2=1）。施工报告：`report-r3.md`、`report-r3b.md`、`report-r4.md`。

**督导自查（可抽查，不必整套重跑）**
- `test_document_registration_cutover + arch_register + prd_registration + prd_register + prd_register_review_gate` **65 OK**
- `test_doc_review_run + m6_review + review_channel + review_model + m8_review_formal_guard` **206 OK**
- `test_drawing_amend + drawing_lifecycle + drawing_lifecycle_e2e + drawing_registry_rebuild + drawing_archive + drawing_reopen + drawing_arch_pin` **110 OK**
- `test_milestones + milestones_confirm + milestones_propose_prd + milestone_arch_gate` **50 OK**
- supervisor 八套 **26F+2E**，失败名集合与 `git archive HEAD` 基线**逐条一致**（`run/toolfix-b9-r4/supervisor/F5.out` vs `run/toolfix-b9-r3b/supervisor/E1-head.out`）
- 生产源码里四类注册事件的裸 `ledger.append` 已为 **0**（只有 `tx.append`）
- `arch check` 0、`drawing check --stage full` pass、`git diff --check` 0、禁写集 `git status` 为空
- 行数：`drawing.py` 1655/1676、`drawing_rituals.py` 280、`drawing_arch_pin.py` 712/713、
  `milestones.py` 875、`supervisor.py` 400/400、`supervisor_queue.py` 399/400、`registration_transaction.py` 189/400

## 判据闭集（M1–M6）

**M1 许可不可伪造（核心）**：`registration_transaction` 的许可是否**只能**由 `tx.verify_receipt` 在拿到本次候选
真实路径与字节后产生；`tx.append` 是否核事件类型/对象/版本/摘要/原链尾；许可是否一次性、退出事务即失效；
`ledger_store` 的纵深防御能否被绕过（`locked=True`、换 Ledger 实例、旧 head、直接构造 payload）。
**反例必须成立**：四类事件裸 append → `E_CAPABILITY /registration`；链尾变化 → `E_HEAD_MISMATCH`。

**M2 测试夹具入口没有进生产**：`tests/registration_support.fixture_append` 只能被测试导入；
生产代码里没有任何路径能触达它（`src/` 不得 import `tests.*`）。且该入口是否在事件里留了可识别标记
（`actor.registration_fixture` 之类），事后可审计。

**M3 五条写路径迁移是否真收口**：图纸 `register`（含 `check_file(register=True)` 默认分支）、
`amend` 的 repair/scope/align、`amend --apply`、`milestones confirm`、督导两处代签——
是否都「锁内取一次 moment → 用本次候选路径与字节过收据门 → 同一 moment 入账」；
幂等重放是否沿用原事件 `at`；`amend --apply` 是否已修掉「用旧正本核新版收据」（外审 P1-1）。

**M4 B20 与 B19**：裁决（`finding.adjudicated`）能否替代收据核验（不能）；缺收据时无论裁决如何都必须 stale；
`milestones confirm` 的 `--now` 是否已不能跨切点（B19）。

**M5 两处回退是否真回退**：`drawing.py`/`drawing_checks.py` 三处 `verdict_day` 是否恢复一致性检查
（只给历史 `today` 不能改写写路径的债务判定日）；Windows 签稿/归档是否按字节、`\r\n` 不被二次翻译。

**M6 无新漏 + 不靠削断言**：75 个测试文件里有没有被**放宽**的既有断言（尤其 3b/3c、唯一 `SealedBytes` 构造点、
唯一 `.raw` 读点、`attempt_count`、pins 顺序、字节冻结；以及 `test_document_registration_cutover` 的 16 例）；
抽查 ≥5 个被改的测试文件，确认改动只是 `append → fixture_append`（必要时 + 新增用例），没有删断言、`skipTest`、
`expectedFailure`、`assertTrue(True)`；预算与禁写集无问题。

## 输出

首行 `pass` / `fail`；`P0/P1/P2` 清单（`file:line` + 触发路径 + 影响 + 最小修法）；末尾 `M1`–`M6` 打勾表。
判 `pass` 时明确写：“许可不可伪造且无绕过；夹具入口未进生产；五条写路径同锁内时点且 apply 误拒已修；
裁决不能替代收据；两处回退到位；75 个测试文件未见削弱断言；预算与禁写集无问题”。
