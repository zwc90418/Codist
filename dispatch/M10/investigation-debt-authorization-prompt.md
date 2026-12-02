# 独立调查：四笔急债从 blocked 到 cleared 的最短合规路径（M10A repair，只读）

你是独立调查 worker。**只调查、不改代码、不写账本、不跑全量测试套件**（会挂死）。产出写进 `-o` 指定的文件。

## 事实基线（已由督导复跑确认，不需要你重新证明）

- 仓库 `F:\codist`；账本 head 1612，`ledger verify --full` 通过；`arch check` exit 0（ARCH rev67）。
- M10A 已收口（`milestone.closed M10A` seq 1610，`docs/closure/M10A.json`，12 AC 含 AC-223）。
- `py -X utf8 -m codist.closure_debt --milestone M10A --now 2026-12-02` **exit 2**，7 笔 blocked：
  - 4 笔急债：PRD 表 `manual_fields` 规则，AC-40 / AC-43 / AC-46 / AC-47（`src/codist/closure_debt.py:21 URGENT_ACS`）；
  - 3 条评审债行（`reviews/REVIEW-DEBT.json` 的到期行）。
- `closure_debt._authorization`（`src/codist/closure_debt.py:148-153`）目前**无条件抛错**：
  「缺有权签发的单笔授权：账本尚无绑定本债 ID、冻结行哈希、理由及 M10 目标的事件契约」。
- 授权凭证索引 `docs/closure/debt-dispositions/M10A.json`（`DISPOSITIONS`，`closure_debt.py:27`）只允许 `{authorization, disposition}` 两个键，值都是仓内 JSON 文件引用 `{path, sha256}`。
- 凭证形状：`_receipt`（`:141-146`）要求文件内 `debt` == 单笔标识、`debt_sha256` == 该行规范化哈希；`_authorization` 还要求 `schema == "codist/debt-extension@1"` 且 `reason`/`target_milestone:"M10"`/`from_due:"2026-11-30"`/`due` 与现行行一致。
- 普通清偿 `_clearance`（`:227-248`）只支持两种现场复核：`prd` 表走 `_verify_prd`（要求该规则**已移出** `prd/PRD-0001.md` 的契约基线，且 AC 的 verify 形状合法），`run_debt` 表走 `_verify_run_debt`（重跑原命令）。其余表一律「缺有效检查绑定」。
- `evidence.waived`（REQ-185）与 `finding.adjudicated@2`（REQ-188）契约已在 M10A 交付；四笔急债**不接受**普通裁决（`_disposition`：`urgent and kind == "adjudicated"` 直接拒）。

## 要你回答的问题（逐条给 file:line 证据，不要泛泛而谈）

1. **授权事件契约怎么加才最小且可复核**：
   - 选「复用 `grant.recorded` 的 `scope.kind`（新 kind，如 `debt_extension@1`）」还是「新增独立事件类型（如 `debt.authorized`）」？给出理由与代价（`ledger_shapes.py` 的 `GRANT_SCOPE_FIELDS`/`SHAPES`/`allowed_roles`、`grant.project_grants` 的撤销与到期投影、`ledger_core.allowed_roles`）。
   - 精确 payload 键集与类型；对象（`object`）该写什么；谁能签发（role）；怎么撤销；怎么防复用（同一笔债只能一条、跨债不能共享）；`check_at`/`--at` 时区语义。
   - `closure_debt._authorization` 应该怎么改：从已验证事件里精确匹配哪些字段、与凭证文件怎么互相绑定、失败码用什么。
2. **四笔急债能不能"真清偿"**：
   - 若必须先改 PRD（给 AC-40/43/46/47 的 `manual` verify 补 `why`/`judge`/`due` 或改成可执行形态），最小改动是什么、`prd/prd-contract-baseline.json` 对应条目怎么退、PRD 注册门需要什么评审证据；
   - 若走 REQ-185 性质豁免，需要哪几件前件（独立性质评审、操作员授权、宿主同树复跑、哈希绑定），四笔各自是否**真的**属于"门禁误报"——如果其中任何一笔其实是真契约缺陷，明确说"不能豁免"。
   - 给出依赖顺序：REQ-197 的授权契约 / REQ-207-209 的文档评审执行面 / PRD 修订与注册 / 四笔处置，谁先谁后，哪一步是硬前置。
3. **3 条评审债行**：逐条列出（artifact kind/id/rev、due、status），各自的最小消账方式；`review_debt` 的现场只读检查该怎么写。
4. **六类非 PRD 债表**（layers/clock/ratchet/capability/manual/review）：现在哪些有逐笔只读复核、哪些没有；补"逐笔只读检查"的最小设计（不新增写路径、不改门禁语义）。
5. **任务拆分**：为一张 M10A repair 图（`operator.override`，不新增/不修改任何 REQ/AC）给任务列表：每个任务的职责、写集（精确到文件）、行数预算（`arch.line_limit` 400 与现有基线，`closure_debt.py` 现 428 行、授权上限 450）、必填测试、入口（EP）/接线（wiring）、交付物。标出哪些改动会**触碰四禁区**（尤其"收窄验收"）：例如若必须修改 `tests/test_m10_debt.py` 已有的 AC-223 断言，说明那是改判据还是加判据。
6. **风险**：这套改动会不会让 AC-223 的现有 4 个用例（`test_prd_check_green_at_close`、`test_each_due_debt_disposed`、`test_batch_due_shift_rejected`、`test_four_urgent_debts_require_separate_settlement`）语义变松；哪些反例必须新增。

## 交付格式

- 结论先行；每条结论后跟 `file:line` 或命令输出。
- 最后一节「建议的任务拆分与施工顺序」用表格。
- 不确定的地方写「不确定」，不要猜。
