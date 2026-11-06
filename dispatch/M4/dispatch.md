# M4 dispatch log

## A2（M4.2 施工，2026-11-05T23:5x+08:00）

- DSH session：`session-2c2ec217-743b-4841-a1f6-951283f706ba`
- workspace：`9db2834c-84db-43b5-a9a5-4b52b4b3c4cf`；title「M4.2 施工：架构门/影响面/占位 + ARCH rev4」
- prompt：`dispatch/M4/A2/prompt.md`（自包含：边界、现状、REQ-91…101/AC-110…125、督导口径、16 个测试模块、临时副本演练、codex 协议、汇报格式）
- 性质：**施工**（代码 + 测试 + ARCH rev4 候选 + 影响面/占位记录 + codex 只读评审）；**不写真实账本、不提交 Git、不改已注册产物**。
- 期望产出：`dispatch/M4/A2/{design.md,ARCH-0001.rev4.md,MILESTONES.rev10.draft.md,report.md,DONE.md}`、`src/**`、`tests/**`、`arch/impacts/**`、`reviews/**`、codex 收据。
- 评审：实施会话自己跑 codex（`gpt-6-astra` / `high` / read-only），到 `P0=0 / P1=0`。
- 督导后续：复核 → 提升候选 → 真实账本 `arch.registered` rev4 + `milestones.confirmed` rev10（预计 +2）→ 全门禁 + 全量测试 → 提交 → 向 operator 汇报。
- 本轮账本（施工侧）：**0**。

### A2 复核记录

- 2026-11-06T01:24：codex 第 2 轮在 worker 写 `DONE`（01:09/01:19）之后才返回，结论 **P0=5 / P1=1 / P2=3，不通过**；`report/DONE` 的 “delivered” 判定为**过早**（异步结果进了同步判据），不采信。第 2 轮全文另存 `dispatch/M4/A2/codex-round2.md`。
- 2026-11-06T01:25：督导已向该会话发回第 2 轮 5 P0 + 1 P1 + 6 条对抗测试要求；要求在 `DONE` 前附第 3 轮 `P0=0 / P1=0` 的实际输出行，并等待 codex 结束后再写结论。
- 督导独立复演（`dispatch/M4/A2/verify/rehearse.py`）已 PASS：临时副本注册后账本 172、`arch check` 0、12 张旧图 `--stage list` 全 0、`milestones check`/`plan --check`/`prd_revision scan`/`claims`/`sources`/`ledger verify` 全 0；真实账本仍 170。**复演不等于验收**：仍以第 3 轮 codex 与真实注册后的复核为准。
- 2026-11-06T02:50–02:52：codex 收口轮 **P0=0 / P1=0 / P2=1**；督导另跑的窄口径复核 **P0=0 / P1=0 / P2=0 ACCEPT**（`codex-final-out.md`）。P2 是 `_stale_applies` 在“影响记录只有 modules、图纸 modules 缺失”时可能漏报 stale，属只读扫描残留，注册主路径被结构门挡住。
- 2026-11-06T02:55：**督导代签并真实注册**：`arch.registered` rev4 **seq 171**（`14a5004f…`，快照 `arch/ARCH-0001.rev4.md`）、`milestones.confirmed` plan rev10 **seq 172**；账本 **172**。`arch check`/`milestones check`/`plan --check`/`prd_revision scan`/`claims`/`sources`/`sources --prd`/`ledger verify`/`impact status`/`review_debt` 全 0；12 图 `--stage list` 全 0。
- 2026-11-06T02:58–03:02：注册后全量首次 2 红，均为测试仍假设“真实 ARCH 是 rev3 / 真实 draft 是 @1”；修 `tests/test_arch_schema_versions.py`（改读物化 rev3 快照）与 `tests/test_cli_exit.py`（副本里显式改回 @1 草案）后 **2018 tests OK**。提交 **`9340847`**。
- 2026-11-06T03:03：派 **A4**（M4.3 图纸）：`session-040c9120-c400-4da3-b087-c24d6391ce39`，prompt `dispatch/M4/A4/prompt.md`；等它交 `DRW-0014.candidate.md` 与 codex 收据。

## A4（M4.3 图纸，2026-11-06T03:03+08:00）

- DSH session：`session-040c9120-c400-4da3-b087-c24d6391ce39`；workspace `9db2834c-84db-43b5-a9a5-4b52b4b3c4cf`
- 前置：ARCH rev4（seq171）、plan rev10（seq172）、账本 172、`arch check` 0
- 产物：`dispatch/M4/A4/DRW-0014.candidate.md`（1 张 `@6`，pin rev4，12 REQ/17 AC，8 任务）、`tests/test_artifact_review.py`（若缺）、codex 收据
- 边界：不写真实账本、不提交、不改已注册产物；注册由督导做（预计 +1 `drawing.validated`）

## M4 收口（2026-11-06T04:04+08:00）

- `DRW-0014` rev1 注册：`drawing.validated` **seq173**（`drawing_hash=16f0e1f9…`，`--stage list/full` 均 0）。
- `milestone.closed` **seq174**；账本 **174**；`docs/closure/M4.json`（`status: closed`、`ledger_seq: 174`、`evidence_digest=23e55e45…`）。
- `closure check --milestone M4` → `ok:true / closed:true / gaps:[] / event_digest_matches:true`；12 REQ / 17 AC / 42 条任务证据。
- 全量 **2035 tests OK**；13 张图 `--stage list` 全 0；`arch check` / `milestones check` / `plan --check` / `prd_revision scan` / `claims --strict` / `sources` / `ledger verify --full` 全 0。
- 注册后派生修复：`plan --write` 重生成 `docs/PROGRESS.md`；`test_review_debt` 12→13；`test_owner_handover` 的 prd/ledger_core 属主改 0014；`test_review_record` 的 rev17 世界排除 DRW-0014。
- 评审：A4 codex 四轮最终 `P0=0/P1=0/P2=0`（第 3 轮 `waiver-ok`、第 4 轮 `final-ok`）；**A6 codex 于 04:21 返回 `P0=0/P1=0/P2=0 ACCEPT`**（`dispatch/M4/A6/codex.md`），确认 M4.json 与账本 seq174、59 条 evidence（42 task + 17 AC）、图纸 hash、占位/债务一致。收口一致性另由 `closure check` 逐字段核对。
- 提交：`9340847`（A2）、`9ae4667`（A2 终稿）、`d202ea0`（A6 计划）、`8b4ce6d`（M4 收口）、`113ae5e`（文档）。
- 遗留：**A3 未做**（夹具隔离 + `#39` 通用判据，任务书 `dispatch/M4/A3/prompt.md`）；M5 评审机器化/裁决。

## A3（M4.2 欠账清理，2026-11-06T19:2x+08:00）

- 开工基线：HEAD `ebc8ab1`、账本 **174**、全量 **2035**、工作树干净、13 张已注册图。
- 范围：① 夹具隔离 (b)（`closure._needs_isolation` 扩 `drawing amend|close|reopen --root tests/fixtures/...`）；
  ② `#39` 判据（green `machine` run 不得只绑 `--help`/`--version`/裸模块）+ **存量 3 条枚举豁免**
  （`drawings/RUN-DEBT.json`，due 2026-12-31，过期即红，checker 打 advisory）；**0 账本事件**。
- 豁免清单（督导预检 `dispatch/M4/A3/precheck_39.py` / `enumerate_39.py`）：
  `DRW-0005 rev5 T05/X-03 (C-03 --help)`、`DRW-0005 rev5 T05/X-05 (C-05 裸 doctor)`、
  `DRW-0007 rev3 T07/X-02 (C-02 --help)`。除这 3 条外任何图变红 → worker 停并报 blocked。
- 任务书：`dispatch/M4/A3/prompt.md`；预计交付 `run_debt.py` + `tests/test_run_debt.py` +
  `test_closure_isolation.py` + `test_machine_run_assert.py` + 收据。
- DSH session：`session-80e7953b-ed04-43ce-b04b-bbd6b0cb8c15`（2026-11-06T19:2x 派工）。
- 后续轮（本轮不做）：A5b 补 `dispatch/DRW-0014/T0*/receipt.md` 8 份；TODO 表的 M4 欠账重 triage。
- 边界：不写真实账本、不提交、不改已注册产物；注册/提交由督导做。
- 结果（2026-11-06T19:59）：`16d479b` 提交；夹具 158 文件哈希两次不变、账本当时仍 174；
  13 图全 0、全量 2104、codex 2 轮最终 0/0/0；见 `dispatch/M4/A3/report.md`。

## A5b（M4 欠账清理续，2026-11-06T20:2x+08:00）

- 开工基线：HEAD `16d479b`（A3 已提交）、账本 174、全量 2104、13 图全 0。
- 范围：① 补 `dispatch/DRW-0014/T01…T08/receipt.md` 8 份（post-hoc，逐条复跑
  `docs/closure/M4.json` 的 42 条 task evidence）；② `reviews/REVIEW-DEBT.json` 追加
  ARCH rev4（15→16）；③ `docs/TODO.md` 三处对账（#39 关闭、G-1 关闭、G-2 转 M5）。
- 边界：不写账本、不提交、不改已注册产物；0 账本事件。
- 任务书：`dispatch/M4/A5/prompt.md`。
- 结果（2026-11-06T21:1x）：8 份收据 + 42 条 evidence 全部复跑 exit 0；`check_receipts.py` PASS（42/42）；
  C-14 全量 hash 差异已在 `8b4ce6d` 干净克隆复现定位（+69 个进度点 = A3 新增 69 测试，无 finding 差异）；
  `REVIEW-DEBT` 16 条、`review_debt check` 0；TODO 三处（#39/G-1 关闭、G-2 转 M5）；
  codex 5 轮最终 **P0=0/P1=0/P2=0 ACCEPT**（`dispatch/M4/A5/codex-round5.md`）；账本当时仍 174。

## M4 重收口（2026-11-06T21:32+08:00）

- 触发：A3 的 +69 条测试改变 M4 的 T08/C-14 全量输出，`closure check --milestone M4` 返回
  `ok:true / gaps:[] / event_digest_matches:false`（旧 digest `23e55e45…`，新 `837da70d…`）。
- 处置：`closure confirm --milestone M4` 追加 `milestone.closed` **seq175**
  （`evidence_digest=837da70d…`、`content_digest=68644a96…`），旧 seq174 保留为历史；
  `docs/closure/M4.json` 同步（`ledger_seq=175`）；账本 **175**。
- 复跑：`closure check --milestone M4` → `closed:true / gaps:[] / event_digest_matches:true`
  （12 REQ / 17 AC / 42 条任务证据）；0 图纸/PRD/ARCH 改动。
- 第二次重收口（2026-11-06T23:47+08:00）：A7 的 +43 条测试再次改变 C-14 全量输出，
  `closure confirm` 追加 **seq176**（`evidence_digest=b5e51ec8…`、`content_digest=d34f5447…`），
  账本 **176**；`closure check --milestone M4` 再次 `event_digest_matches:true`。
  以后 M5 新增测试造成的漂移按 append-only 记历史，不再重收口。

## A7 / M4.5 链完整性（2026-11-06T22:1x+08:00）

- 开工基线：HEAD `745e9a3`、账本 **175**、全量 **2104**、工作树干净。
- 范围（4 件，0 账本事件）：① `prd check --fail-on <CODE>`（AC-68/69 按码收紧）；
  ② `drawing registry rebuild [--check]`（账本事件→registry 的修复面，fail-closed）；
  ③ 36 类事件 payload 形状全表 + totality（历史 175 条必须全过）；
  ④ 真两进程跨进程锁测试（杀死不死锁）。
- 边界：不写账本、不提交、不改已注册产物；真实仓库 registry rebuild 必须零字节变化。
- 任务书：`dispatch/M4/A7/prompt.md`。
- 结果（2026-11-06T23:0x）：4 件全部落地；全量 **2147 tests OK**（+43）；账本仍 **175**；
  codex 2 轮（第 1 轮 P0=0/P1=3/P2=1 → 修锁内重建、重复事件 prd.hash、payload 错误结构化、
  纯字节漂移 → 第 2 轮 **0/0/0 ACCEPT**）；`prd --fail-on E_AC_UNREACHABLE` 退 3、
  `registry rebuild --check` 0（95 条、无 diff）、`ledger verify --full` 0、13 图全 0。
- 后续轮：全链覆盖收据（M5 前最后一轮），然后把 4 项 TODO 状态收口。

## A8（全链覆盖收据，M5 前最后一轮，2026-11-06T23:1x+08:00）

- 开工基线：HEAD `08de323`、账本 **175**、全量 **2147**、工作树干净。
- 范围：只读收据——五阶段（需求讨论/PRD/ARCH/里程碑/图纸）门禁实跑 + REQ/AC 覆盖计数
  + 未覆盖分组（M5/M6）+ 收口摘要对账（seq175）；**0 账本事件、不改任何已注册产物**。
- 不覆盖（收据里明写）：agent review（M5）；6 条作者体验（M6）。
- 任务书：`dispatch/M4/A8/prompt.md`。

## 交接会话（onboarding，不动工）

- 时间：2026-11-05T22:1x+08:00
- DSH session：`session-556401ae-26b1-4f50-9617-dabdc0dfd335`
- workspace：`9db2834c-84db-43b5-a9a5-4b52b4b3c4cf`
- prompt：`dispatch/M4/KICKOFF.md`（自包含：接手时状态、M3 全轮次、遗留转入 M4、第一轮建议、红线）
- 性质：**了解现状**。允许写 `dispatch/M4/onboarding.md`；不写账本、不改代码/图纸/PRD、不提交 Git、不派工。
- 期望产出：`dispatch/M4/onboarding.md`（≤1 页）：现状确认（数字与账本）、M4 第一轮切法建议、与 KICKOFF 不符的事实。
- 督导后续（operator 确认 onboarding 后）：由下一棒决定 M4 第一轮（建议先 M4.0 设计轮：REQ-72 细化 +
  `review.jsonl` 契约 + 夹具隔离并入哪张图），再派工；本轮不动账本。
- 本轮交接提交：`c0f6197`（KICKOFF + HANDOFF/TODO 指针）；此前 `b1c1c7b` / `5152e16`（PRE-M4 清账与复核）。
