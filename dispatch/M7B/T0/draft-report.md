# M7B T0 草稿回执（r2，按 codex-r1 修复）

`STATUS: blocked`

> 声明：本回执仅代表 M7B T0 草稿（经 T0-FIX 按 `dispatch/M7B/T0/review/codex-r1.md` 修复）的落盘与只读检查结果；未签字、未注册、未写账本/REGISTRY、未写 `reviews/`、未碰 `arch/grants/**`、未操作 Git、未跑全量测试。**当前状态为 `blocked`，不可直接注册，需先由督导核验 grant、补齐跨图移交与评审记录，再按顺序注册。**

## 1. 改动文件清单（`file:line` / 行数）

| 文件 | 变更类型 | 总行数 | 关键落点（`file:line`） | 摘要 |
| --- | --- | ---: | --- | --- |
| `reqdiscuss/codist/2026-11-21-m7b-impact-alignment.md` | 新建 | 42 | `L1-L42`（5 个 `##` 小节） | M7B 规范需求讨论源（覆盖 REQ-153..157；`L27-L28` 与 REQ-155 语义一致） |
| `reqdiscuss/codist/coverage.json` | 修改 | 1946 | 末尾新增 5 条锚点判定 | `2026-11-21-m7b-impact-alignment#01..#05 → REQ-153..157`（共 373 锚点） |
| `reqdiscuss/codist/claims.json` | 修改 | 15150 | 末尾新增 24 条 M7B 断言；`L8200` 起回填 32 条 `2026-11-15-m7-worker` 严格元数据 | 共 1359 条断言（本轮新增 24 条 + 历史回填 32 条，未改任何旧 verdict/target/reason） |
| `docs/anchors.baseline.json` | 修改 | 1497 | 历史回填 61 条 `L843-L1086`；M7B 新增 5 条 `L1087` 起 | 相对 HEAD **新增 66、删除 0**（61 历史回填 + 5 M7B 新增，共 373 锚点，与 `coverage.json` 对齐且未删旧锚点） |
| `prd/PRD-0001.md` | 修改 | 5143 | rev35 声明 `L3`；修订 `REQ-66` `L927`、`REQ-126` `L1600`、`REQ-129` `L1633`；新增 `REQ-153..157` `L1899-L1952`（含 `REQ-155` `L1922` 修正为“非空且每项只取四种之一，收口时所列项全部成立”）、`AC-179..183` `L4814-L4977`（含 `AC-181` `L4883` 同步） | `revision: 35`（未签字）；157 REQ / 183 AC；`prd_hash = 5cdc9d6220954c74ac6ff9d6c5a1344442411afb22a949c1d60ab5e51ab804a2` |
| `arch/ARCH-0001.md` | 修改 | 2815 | rev26 摘要 `L6`；ratchet 基线标记保留 `L23`/`L25`/`L645`；`revision: 26` `L824`、`prd.hash` `L830`；组件认领 `L942`/`L964`；6 个 `planned` 模块 `L1417-L1620` 及 `target_state` `L2605-L2615`；`ADR-018` `L2138` | `revision: 26`（未签字）；pin `PRD rev35`；6 个 `planned` 模块；`arch_hash = 631fe301a787b31ea3fcd99aa500046647e8cc1553806c1fe303278921ea270f` |
| `arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json` | 新建 | 115 | `L1-L115`（`head.hash` `L85`、`diff_sha256` `L101`、`rationale` `L112`） | `codist/impact@1`（保留真实 33 模块 `affected` 不删缩；修正 `rationale` 为“组件 ID 无增删，但 `spec-arch` 与 `gates` 的 `req_refs` 有修改”；`diff_sha256 = 498eb81e23204b04397c686153ecd86c2142245a026a32765ccb314ac915a955`） |
| `docs/MILESTONES.draft.md` | 修改 | 414 | `M7B` `L3`/`L23-L35`；pin `L32`/`L111`/`L405`；`scale_hint` `L407-L412` | 插入 `M7B`（`after: [M7]`、`REQ-153..157`），`M8` 改 `after: [M7B]`，`target=derived_count=12`，同步新 `PRD rev35` / `ARCH rev26` 哈希 |
| `drawings/DRW-0022.md` | 新建 | 3024 | §5 边界与 grant `L48-L88`；26 模块 `L131-L334`（补齐 `arch_register`/`arch_clock`/`arch_evidence`/`review_checks`）；`EP-01..EP-20` `L365-L685`；`W-01..W-43` `L688-L1334`（移除全部代绑）；`forbidden` `L1353-L1366`（放行 `arch/ARCH-0001.rev27.md`）；`handover` `L1367-L1399`；`T01..T06` `L1400-L3021`（T01 `owners`/`writes`/`modified`、T03 `writes`+`--pair` 步骤 `C-03`、T06 ARCH27 候选稿 + `ratchet-diff.md` + 12 道终验 `C-10..C-23`） | `@7` rev1（未签字）；milestone `M7B`；逐字声明 10 个测试侧路径；默认严格门无 `--no-strict`；`drawing_hash = f222293b1fb657e7c39dfc81a24ad00fa08fee01adb40712f46666fdc195f48d` |
| `dispatch/DRW-0022/dry-run.md` | 新建 | 41 | `L1-L41` | 未注册草稿只读干跑（同步绑定 `rev1` / `f222293b`，`review=not_applicable`，列明 7 条缺口含 grant 与 4 条 `E_OWNER_DUPLICATE`） |
| `dispatch/M7B/T0/run/01..07-*.out` | 重采 | 7 个文件 | 见 §2.1 | 7 条收尾检查命令重采的完整原始输出与 exit code；命令头统一为稳定占位符 `CMD: python -m ...`（无本机绝对路径） |

- **派工前已有差异备注**：`docs/TODO.md:1101` 处差异早于 T0 派工存在，本轮 T0 与 T0-FIX 均未修改该文件。
- **禁区核验（只读确认均未改动）**：`ledger/current.jsonl` 仍为 296 行（末条 `seq=296 milestone.closed`）；`prd/REGISTRY.json`、`arch/REGISTRY.json`、`drawings/REGISTRY.json`、`docs/plan.milestones.json`、`reviews/**`、`arch/grants/**`、`arch/ratchet*`、`src/codist/**`、`tests/**` 均未写入。

## 2. 检查与核验结果（区分实测 / 静态核对 / 待督导验证）

### 2.1 原始命令实测（全部带独立 `.out` 原始输出，未使用 `--no-strict`）

| # | 命令 | Exit Code | 原始输出路径 | 实测结果与首个失败码 |
| --- | --- | ---: | --- | --- |
| 1 | `python -m codist.sources check --prd prd/PRD-0001.md` | **0** | `dispatch/M7B/T0/run/01-sources-check.out` | 通过（`codist：全部章节都有判定`） |
| 2 | `python -m codist.claims check --prd prd/PRD-0001.md --strict` | **0** | `dispatch/M7B/T0/run/02-claims-check.out` | 通过（0 findings） |
| 3 | `python -m codist.prd check prd/PRD-0001.md` | **2** | `dispatch/M7B/T0/run/03-prd-check.out` | 共 146 条：1 条 `E_CONFIRMATION_MISSING`（未签字）+ 1 条 `E_PRD_BASELINE_PIN`（基线钉在 rev34，非 T0 写范围）+ 117 条历史 `E_AC_UNVERIFIABLE`（被 rev34 基线覆盖）+ 27 条非阻塞 `warn` 级 `E_AC_UNREACHABLE`（24 条为待 T1–T5 交付的 `AC-179..183`、3 条为既有）。新增 `REQ-153..157`/`AC-179..183` 与修订 `REQ-66`/`126`/`129` 无 block 错。 |
| 4 | `python -m codist.arch check arch/ARCH-0001.md` | **2** | `dispatch/M7B/T0/run/04-arch-check.out` | 1 条阻塞：`E_ARCH_PRD_MISMATCH /prd/rev`（`prd/REGISTRY.json` 尚未登记 `PRD-0001 rev35`）。 |
| 5 | `python -m codist.milestones check` | **2** | `dispatch/M7B/T0/run/05-milestones-check.out` | 1 条阻塞：`E_MS_PRD_MISMATCH /prd/rev`（`PRD-0001 rev35` 尚未入账本 `[1..34]`）。 |
| 6 | `python -m codist.plan --check` | **2** | `dispatch/M7B/T0/run/06-plan-check.out` | 1 条阻塞：`E_PROGRESS_STALE`（`docs/PROGRESS.md` 不在 T0 写范围，待督导注册后跑 `codist.plan --write`）。 |
| 7 | `python -m codist.drawing check drawings/DRW-0022.md` | **2** | `dispatch/M7B/T0/run/07-drawing-check.out` | 共 17 条阻塞：① 上游未注册/未签字 13 条（`E_PREREQUISITE_UNKNOWN` x6、`E_MILESTONE_UNKNOWN` x1、`E_ARCH_PIN_UNKNOWN` x1、`E_PLACEHOLDER_MISSING` x1、`E_PRD_HASH_MISMATCH` x3、`E_CONFIRMATION_MISSING` x1）；② **跨图移交缺失 4 条 `E_OWNER_DUPLICATE`**（`arch_clock`、`arch_evidence`、`arch_register` 与 `DRW-0008` 冲突；`review_checks` 与 `DRW-0016` 冲突）。无结构、接线、负例码、`E_STEP_CMD_UNRESOLVED`、`E_MACHINE_RUN_NOT_ASSERTING` 或 strict `E_AC_UNREACHABLE` 报错。 |

### 2.2 静态核对（不替代独立 CLI 实测）

- **跨文档哈希一致**：`PRD-0001.md` 内容哈希 `5cdc9d6220954c74ac6ff9d6c5a1344442411afb22a949c1d60ab5e51ab804a2`、`ARCH-0001.md` 内容哈希 `631fe301a787b31ea3fcd99aa500046647e8cc1553806c1fe303278921ea270f`、`impact@1` `diff_sha256` `498eb81e23204b04397c686153ecd86c2142245a026a32765ccb314ac915a955`、`DRW-0022.md` 内容哈希 `f222293b1fb657e7c39dfc81a24ad00fa08fee01adb40712f46666fdc195f48d` 均已由解析脚本重算对齐（`dry-run.md` 同步绑定 `f222293b`）。
- **操作员 grant 文件存在（只读核对，未改动）**：`arch/grants/GRANT-M7B-T0-T01-2026-11-22.json` 至 `GRANT-M7B-T0-T06-2026-11-22.json` 均已就位，统一 `schema: codist/impact-grant@1`、`owner: operator`、`scope: {drawings: ["DRW-0022"], milestones: ["M7B"]}`、`capability_ref: operator@2026-11-22T00:55+08:00:M7B-T0-impact-gate`、`expires_at: 2026-12-31T23:59:59+08:00`。
- **任务级写权声明静态核对**：以注册后合并 `OWNERS.json` 视图跑 `ownership.declaration_issues` 对 T01–T06 全部返回 0 条 `E_SCOPE_DECL_INVALID`；`01..07-*.out` 均无本机用户目录路径。
- **未留独立实测输出项声明**：目标对 `(PRD rev35, ARCH rev26)` 的 `impact@1` 端到端校验（需两份上游先入账本）与干跑复核均无独立 CLI `.out` 输出，不计入“实测通过”。

### 2.3 待督导验证与阻断项（T0-FIX 权限边界外，须督导处理）

1. **影响面 hold 与操作员 grant 核验（P1-1）**：`arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json` 保留真实 `affected`（33 模块，与 `DRW-0022` 相交 14 模块含 6 个新增 `planned` 模块），升到 PRD35/ARCH26 后注册 `DRW-0022` 会触发 `E_IMPACT_HOLD`。须由督导核验已存在的 6 份授权 `arch/grants/GRANT-M7B-T0-T01-2026-11-22.json`…`GRANT-M7B-T0-T06-2026-11-22.json` 以放行 `DRW-0022` 注册与 `T01`–`T06` 派工；**待 T03 把该影响面记录原地升为 `codist/impact@2`、T04 落地 `alignment` 对齐流后，督导必须复核并撤销/退役上述临时 grant**。
2. **4 个跨图模块移交补齐（P1-2）**：`DRW-0022` 已诚实声明 `arch_register` / `arch_clock` / `arch_evidence`（原属主 `DRW-0008`）与 `review_checks`（原属主 `DRW-0016`），`07-drawing-check.out` 实测报 4 条 `E_OWNER_DUPLICATE`。须由督导在注册 `DRW-0022` 前于 `DRW-0008` 与 `DRW-0016` 补齐合法 `handover`（或按督导流程移交）。
3. **四制品独立评审门、签字与顺序注册（P2-1）**：
   - **PRD rev35**：先落独立评审记录 `reviews/PRD-0001.rev35.review.json`（或占位），补 `prd/PRD-0001.md` 的 `confirmation` 并更新 `docs/prd-contract-baseline.json`（切到 rev35，不增历史豁免），再执行 `python -m codist.prd register prd/PRD-0001.md`。
   - **ARCH rev26**：待 PRD rev35 入账后，先落独立评审记录 `reviews/ARCH-0001.rev26.review.json`，补 `arch/ARCH-0001.md` 的 `confirmation`，更新 `arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json` 的 `capability_ref`（替换 `pending:supervisor-confirm#M7B-T0-draft`），再执行 `python -m codist.arch register arch/ARCH-0001.md`，并在入账后由督导实测 `python -m codist.impact check`。
   - **里程碑 M7B 计划确认**：须先过独立评审记录门（`src/codist/milestones.py:589`，落 `reviews/MILESTONES.rev<n>.review.json` 或占位），再执行 `python -m codist.milestones confirm docs/MILESTONES.draft.md` 生成 `docs/plan.milestones.json`，随后跑 `python -m codist.plan --write` 消除 `E_PROGRESS_STALE`。
   - **DRW-0022 rev1 注册**：在核验 6 份 grant、补齐 4 模块跨图移交、落 `reviews/DRW-0022.rev1.review.json`（astra 只读复审）与真干跑记录、补 `confirmation`（`drawing_hash = f222293b1fb657e7c39dfc81a24ad00fa08fee01adb40712f46666fdc195f48d`）后，按正式入口执行：
     `python -m codist.drawing check drawings/DRW-0022.md --stage full`（默认严格，不用 `--no-strict`；不存在 `codist.drawing register` 子命令）。
4. **基线与 claims 历史回填核对（P2-3）**：督导复审时请一并核对 `docs/anchors.baseline.json` 的 +66 锚点（61 历史回填 `L843` 起 + 5 M7B `L1087` 起，0 删除）与 `reqdiscuss/codist/claims.json` 的 32 条 `2026-11-15-m7-worker` 历史严格元数据补齐（`L8200` 起，未改旧 verdict/target/reason）。

## 3. 回执结论

**当前状态 `blocked`：需先由督导完成复审（astra r2）、核验 `GRANT-M7B-T0-T01..T06-2026-11-22.json`、补齐 `DRW-0008`/`DRW-0016` 四个跨图模块移交与四制品评审记录门，再按顺序（PRD rev35 → ARCH rev26 → Milestones M7B + `plan --write` → `drawing check drawings/DRW-0022.md --stage full`）执行注册。**
