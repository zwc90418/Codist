## 36. 接任督导开工：清欠账两轮 + PRD rev39 注册（2026-11-25T01:12–02:45+08:00）

**接任与放行**：01:12 接管 `f350629`；理解确认书 7 条质疑全部成立（HEAD 实为 `f350629`、全量套件实为 7 红、
`--by agent` 会重犯 rev38 的红、claims 计数 117/234/14、机器只校验授权串形状、M9 是 10 个需求锚、交接书实为 10 节），
`HANDOVER.md` 已加「勘误 v2」；01:47 `HANDOVER-GO.md` 放行（提交 `e6f72d5` / `99c7b23`）。

### 36.1 D1：claims 机械迁移（strict 365 → 0）

- 实测把问题缩到一条根因：**1476 条判定的 `digest` 与当前切分器逐条相等**（文本未变），其中 **117 条是 `init` 骨架**
  （只有 `verdict/digest/anchor`），缺 `kind`、`text`、`full_digest`、`section_digest` → 117 SHAPE + 117×2 STALE；
  这 117 里 14 条是 `verdict=prd` 的来源条款，`check_strict` 只在 `stale=False` 时计入 `claimed`，
  故连带 14 条 `E_REQ_NO_CLAIM`。**365 = 117 + 234 + 14，与实测逐条对上**。
- 处置：新增 `scripts/claims_migrate.py`（默认只报不改、`--apply` 走 `claims_store.save`、
  判据**只有** `digest` 相等、不做相似度猜测、不创建缺失条目、幂等）；`claims.json` 纯 **+468 字段行**（117×4），
  1476 条的 `verdict/target/reason/atomic/owner/note` 逐条比对 **0 差异**；新增 `tests/test_claims_migrate.py`（5 条）。
- **不建 `claims-baseline.json`**：残差 0（`missing-entry` 0、`digest-drift` 0、text 不同 0）。基线的用途是冻存量，
  没有存量就不该凭空造一个——改为一条"形状回归"测试把债务钉死（真实仓库里不存在缺 `kind`/`full_digest` 的条目）。
  新增条款仍从严重判：`init` 骨架 → `undecided` → strict 红。

### 36.2 D2（R06）：绿基线 7 红 → 0

- 根因 A：rev38 用 `--by agent` 代签且没有 waiver 文件 ⇒ `test_artifact_review` 两条签名称谓断言红。
  **不重签**（账本 append-only，重签只会再加一条事件、断言照样看到旧事件），补
  `dispatch/M8/waivers/operator-signature-rev38.md` + 测试 rev38 分支（照 rev29/32/35/36/37 的既有手法）。
  **rev39 起恢复 `--by operator --authorized-by`。**
- 根因 B：`docs/plan.milestones.json` 的 `arch` pin 停在 **rev29**（draft 却是 rev32），且 rev38 之后没有
  `milestones.confirmed`（最后一条 seq327 = prd_rev37，`plan_digest=b9601e8844c7`）⇒ `test_c4`（`AC-154/c4`）、
  `test_scaffold_gate`、`test_t12fix2_write_isolation` 三条红。用机器入口 `codist.milestones confirm` 修
  （**seq 416**，`prd_rev=38`，arch pin 32，`capability_ref=operator@2026-11-25:supervisor-handover#MS28`），
  并落 `reviews/MILESTONES.rev28.placeholder.json`。**踩坑**：占位的 `artifact.hash` 必须用 `milestones.confirm`
  那一份 `plan_digest`（`sha256_hex(canonical_bytes(plan_document(block)))`），不是草案机器块的 `content_hash`；
  第一次用错了口径，占位被 `E_PLACEHOLDER_SHAPE` 拒。
- 期望更新：`test_review_debt` 28→30、`test_review_debt_retro` 未清列表补 rev38/rev32 两条占位债。
- **验证**：12 道门禁全 exit 0；全量 **Ran 3660 tests / OK (skipped=3)**。提交 `ce2c919`。

### 36.3 D3：M9 需求进权威（PRD rev39）

- 讨论稿移回 `reqdiscuss/codist/2026-11-24-m9-supervisor.md`；13 锚点判为 **10 个 `prd`**（`#02`–`#11`）
  + **3 个 `out_of_scope`**（`#01` 边界与 5 条不做 / `#12` rev37 映射说明 / `#13` 八项拍板记录）；
  113 条条款判定按锚点继承落地（脚本 `dispatch/M9/d3_write_coverage.py`，判据是我给的锚点裁决，不猜）。
- PRD rev39：**新增 10 条 REQ（`REQ-172`…`REQ-181`）与 10 条 AC（`AC-198`…`AC-207`）**，`requirements` 171→181、
  `acceptance` 197→207；既有 171 条 REQ 与 197 条 AC **逐条 0 改动**，`goal`/`out_of_scope`/`undecided`/`schema`/`title` 0 改动。
- 签名：`prd confirm --by operator --authorized-by "operator@2026-11-25:supervisor-handover#PRD39" --resign`
  → `prd_hash=35fdee149a2f34a0ed4dcf5a24304a11c84e0f8be1a88ea739973743eb84f1b5`，`prd register` 已落账；
  `docs/prd-contract-baseline.json` 的 `prd` pin 重冻到 rev39（53 条契约债原样保留）；
  `prd check` exit 0（144 warn：109 契约债 + 35 条未实现 AC 的 `E_AC_UNREACHABLE`，与 rev38 同类）。

### 36.4 本轮的三处偏差（据实记）

1. **新 REQ 是 10 条，不是交接书估的 9 条**：原表把 `#10`（交接班租约）与 `#11`（临时单独任务）合成一条。
   两者是不同能力、不同验收面（R3 逻辑归属 / R16 变更理由），合写会让一条 REQ 的 `statement` 塞两种职责。
   GO 原文「以你实测为准」，故拆成 10 条，`plan.milestones` 的 M9 `req_refs` 同步到 15 条。
2. **`REQ-08/11/169` 没加指回句**：三者正文已 300/294/294 字，追加任何 `REQ-17x` 都超 300 上限
   （`E_FIELD_OUT_OF_RANGE`）。衔接改由 `REQ-172`…`REQ-181` 的 `source_refs` 与各自 `statement` 承担，
   `REQ-08/11/169` 一字未改。
3. **评审债从 30 涨到 33**（本轮 +3：`PRD-0001 rev39`、`ARCH-0001 rev33`、`MILESTONES rev29`，均占位、`due=2026-12-31`）。
   这是"先注册、后批处理复核"的代价，按操作员 2026-11-24 的收束期纪律，全部并入 M9 收口前一次性 astra 批次销账。
   每次新增占位都会顶掉 `test_review_debt` 的硬编码计数——**合并成一批改一次**，不逐条改。

### 36.5 下一步

ARCH rev33（钉 rev39 + `supervisor` 组件与 12 个 planned 模块 + `supervisor.handover` 事件）→ `arch register` →
`milestones confirm`（plan rev29）→ 债务合并批 → 12 门禁 + 全量 → 提交 → `impact@1` → M9 出图。
