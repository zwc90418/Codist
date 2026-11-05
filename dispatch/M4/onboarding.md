# M4 接手 onboarding（2026-11-05，督导）

> 性质：**只读了解 + 本文件**。未改代码/图纸/PRD/账本，未提交 Git，未派工。
> 依据：`dispatch/M4/KICKOFF.md`、`docs/{HANDOFF_TWO_MACHINES,TODO}.md`、`docs/plan.milestones.json`、
> `dispatch/PRE-M4/**`、`dispatch/M3/ROADMAP-2026-11-04.md` §6。

## 0 结论（先行）

1. **现状与 KICKOFF §1 一致**：账本、PRD、12 图、M3 收口、确认记录、门禁、测试数逐项实测无出入（§1）。
2. **5 条 KICKOFF 未覆盖、会影响排期的事实**（§2.3–§2.7），其中 ARCH 一条把第一轮从“直接出图”改成“先 ARCH rev4”。
3. **需要 operator 定 3 件事**（§4）：夹具隔离选型、M2/M3 摘要漂移处置、ARCH rev4 范围；另有 1 个设计口径
   （制品评审是否机器门）由 M4.0 给结论，定之前不派工。

## 1 实测（只读，2026-11-05 21:5x–22:1x）

| 对象 | 实测 | 与 KICKOFF |
|---|---|---|
| HEAD | `cfdfce3`（开工时 `c0f6197`；21:54 外部提交 `dispatch/M4/dispatch.md`，ahead 139→**140**） | 一致（“`5152e16` 之后那次提交”即 `c0f6197`） |
| 账本 | **166** 条：seq164/165 = M3 收口、seq166 = `milestones.confirmed` rev7 | 一致 |
| PRD | rev17 `fbf19548…`，**90 REQ / 109 AC** | 一致 |
| 图 | 12 张：0001 r28、0002 r25、0003 r16、0011/12/13 r1（`@6`）；0004 r5、0005 r5、0007 r3、0008 r4、0009 r2、0010 r3 | 一致 |
| M3 closure | `ok:true` / `gaps:[]` / `event_digest_matches:true`，digest `eb628d84…`，17 REQ / 19 AC / 64 任务证据，`appended:false` | 一致 |
| `milestones.confirmed` | **18** 条，最新 seq166 | 一致 |
| 门禁 | `plan --check` / `milestones check` / `claims --strict` / `sources check` / `ledger verify --full` 全 exit 0 | 一致 |
| 测试 / TODO | 静态 `def test_` = **1808**（本轮未跑全量，§5）；`- [ ]` **31** / `- [x]` 69 | 一致 |
| 工作树 | closure 跑脏 3 个夹具目录 10 个文件（与 `PRE-M4/closure-check-m3.txt` 逐字相同），复位后**干净**；账本仍 166 | 一致 |

## 2 KICKOFF 未覆盖 / 需要补的事实

1. **HEAD 在本会话中被外部推进**：`c0f6197` → `cfdfce3`（只加 `dispatch/M4/dispatch.md`）。不是我的提交；
   本文全部实测在 `cfdfce3` 上。
2. **别误读 `closure check --json` 的 `idempotent:false`**：它只有 `confirm` 在“同证据不追加”时才置 true
   （`src/codist/closure.py:445`、`:577`），`check` 恒为默认 false；判断漂移只看 `event_digest_matches`。
3. **夹具根因可收窄到 3 个目录**：真正写脏工作树的是 5 条 `drawing amend|close|reopen`（`amend-cycle`/
   `close-cycle`/`scope-change`）。`DRW-0011` 的 19 条 `--root tests/fixtures/{dispatch-once,note-inbox}`
   **不脏树**——这两个夹具自带 `.gitignore`，ledger/runs 不入库。修法只覆盖前 3 个目录。
4. **ARCH rev4 是 M4 图纸的前置，KICKOFF §7 没写**：`ARCH-0001` rev3 明写“`review` 是 M4 的评审记录模块……
   M4 立项时再升 ARCH”（`arch/ARCH-0001.md:146-149`），`review` 组件当前 **0 模块**。而 `@6` 图纸要求
   `architecture.modules ⊆ ARCH` 且 pin 最新 ARCH → 必须先 **ARCH rev4 + `arch.registered`**（+1 事件）再出图；
   rev4 需 operator 授权（与图纸升版同口径）。
5. **夹具隔离的代价 KICKOFF 只写了一半**：这 5 条命令同时是 M2（evidence 31/32）与 M3（evidence 24/30/32/
   33/34）的证据来源 → **改法 (a) 与 (b) 都会让 M2/M3 摘要重算**，只差账本事件数（(a) +4，(b) 0）。
   而 (a) 目前**没有机制**：step 是单条 argv，`closure` 只在 `--write`/`ledger rotate` 时隔离
   （`closure.py:235-240`），“先复制再跑”要新增 helper 或加一步；(b) 只扩写命令白名单（约 5 行 + 测试），
   且隔离后写操作落在副本，连续两次 check 都从干净树开始（`design-notes.md` §1 的证据语义顾虑可直接用
   “同树改前/改后 digest 对比”验证）。
6. **M1/M2 的 `event_digest_matches:false` 未复跑**（各需一次 closure，M1 含整仓 discover）；采信交接。
7. **M4 不是从零开始**：`flow_model` 已有 `REVIEWING/ACCEPTED` 与 `review.requested→review.received→
   task.accepted`（`flow_model.py:89-93`）；`EVENT_TYPES` 已有 `review.*`、`finding.*`、`polish.requested`，
   角色已有 `reviewer`。缺的是 `codist.review`/`codist.findings`/`prompts/review.md`/`reviews/RV-*/` 与 17 码；
   `reqdiscuss/codist/REVIEW.draft.md` 已写全契约（记录类型、p0–p3 原文、越界口径、17 码、12 finding 码、
   p3 一生、账本接口），PRD 的 AC-18/21/23/24/26/73/91 已钉死验收命令。

## 3 建议的第一轮切法（**未确认**，供 operator 讨论）

| 轮 | 内容 | 账本 |
|---|---|---|
| **M4.0 设计** | `dispatch/M4/design.md`：review.jsonl 记录类型与 seq、RV id 分配、`review.requested/received` payload 与 `validate_payload`、p2 债务真值 + `codist.findings` CLI、p3→`polish.requested`、blast 输入、清单确认 `BLOCK_CONFIRM_REQUIRED`、closure 门读 review 状态、**REQ-72 制品评审归宿**、ARCH rev4 delta、图纸切分与“不做”清单 | 0 |
| **M4.1 夹具隔离** | 按 §4-1 决策：(a) 升 `DRW-0004`/`DRW-0012` 或 (b) 改 `_needs_isolation`；验收=连续两次 `closure check --milestone M3` 不脏树 + digest 对比 | 4 或 0 |
| **M4.2 ARCH rev4** | `review` 组件补模块（`review`/`findings`，`prompts/review.md` 视切分）、层与职责；`arch check` 0 → `arch register` | 1 |
| **M4.3 M4 图纸** | 2–3 张 `@6`（pin ARCH rev4），覆盖 9 REQ / 11 AC；干跑 + 注册；制品评审门若已实现，首图/首版即其实证 | 2–3 |
| **M4.4+ 施工** | review check/render、findings、closure 门、制品评审；B3 四档语义、`#39` 后半按 TODO 到期并入 | 0 |
| **M4.x 收口** | `closure check/confirm M4` + codex + 文档 | 1 |

预算约 **6–10 条**（视 §4 决策），比 M3 的 15 少；每轮写前单独报 seq。

## 4 需要 operator 定（定了才动工）

1. **夹具隔离 (a) vs (b)**：建议 **(b)**——两者都要付 §2.5 的摘要重算，(b) 0 事件、无新机制；若选 (a)，
   先定 helper 入口归属（新模块要先进 ARCH rev4）。
2. **M2/M3 摘要漂移处置**：接受 false（符合“只对最新一轮有效”；M4 收口后 M3 也不再是最新）还是重收口
   （+1/+1）。建议**接受 false** 并在 M4 收口记录写明原因。
3. **ARCH rev4 范围**：建议只补 `review` 组件模块；G-1（内容快照 `arch@3`）按 `design-notes.md` §3 留 M4+。
4. **制品评审是否机器门**（M4.0 出结论）：REQ-72 的“不设机器强制校验”指不判评审**质量**，还是不判
   **结论是否存在**？前者=注册只记录不阻断，后者=注册门要一条结论记录；AC-91 的 `test_artifact_review`
   只在后者下才有机器意义。两种读法决定图纸把哪个门写进 AC。

## 5 我没做的

未跑全量测试（1808 为静态计数，末次全量在 `5152e16` 的收据）；未跑 M1/M2 closure（成本高且再脏夹具）；
未改任何文件（除本文件）、未提交、未派工、未写账本。
