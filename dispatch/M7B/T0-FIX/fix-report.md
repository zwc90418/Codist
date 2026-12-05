# M7B T0-FIX 修复报告（对应 `codex-r1.md` P1=7 / P2=5）

`STATUS: FIX_DONE`（草稿修复完成；T0 整体仍保持 `STATUS: blocked`，待督导复审、核验 grant 与顺序注册）

> 边界核验：未注册、未签字、未写 `ledger/**`、未写三个 `REGISTRY.json`、未写 `docs/plan.milestones.json`、未写 `reviews/**`、未碰 `arch/grants/**`、未碰 `arch/ratchet*`、未碰 `src/codist/**` / `tests/**`、未跑 Git、未跑全量测试、未创建 `report.md`。`ledger/current.jsonl` 保持 296 行。

## 1. P1 逐条闭环（7 / 7）

| 编号 | 缺陷 | 修法与落点（`file:line`） | 剩余项（督导侧） |
| --- | --- | --- | --- |
| **P1-1** | 影响面 `E_IMPACT_HOLD` | 未删缩 `arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json:27-61` 的真实 33 模块 `affected`。在 `drawings/DRW-0022.md:50-57`（§5）、`arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json:112`、`dispatch/DRW-0022/dry-run.md:24` 与 `dispatch/M7B/T0/draft-report.md:3`/`L51`/`L66` 明确写明：由已存在的 `arch/grants/GRANT-M7B-T0-T01..T06-2026-11-22.json`（未改动）按 operator 授权放行 DRW-0022 注册与 T01–T06 派工，并在 T03 落 `@2`、T04 落 `alignment` 后复核/撤销；回执结论改为“需先由督导核验 grant 与顺序注册”，状态改为 `STATUS: blocked`。 | 督导在注册前核验 6 份 grant，并在 T03/T04 交付后复核/撤销。 |
| **P1-2** | T1–T5 写权与交付物混淆 | 不再以 `deliverables[]` 冒充写权：① 在 `drawings/DRW-0022.md:307-334` 补齐 4 个遗漏跨图模块（`arch_register`、`arch_clock`、`arch_evidence`、`review_checks`，共 26 模块）并同步进 `handover[]`（`L1367-L1399`）、`wiring[]`（`W-27..W-30` `L1080-L1139`）与 T01/T02 `declarations.authority_of`；② 消除 `drawing_codes` 的 T01/T04 冲突：T01 补 `drawing_codes#reexport_other_codes`（`W-31` `L1140`）与 `handover` T01→T04（`L1370-L1371`），同步整理 `drawing_schema`（T01→T04）、`closure`（T01→T04→T05，把 `closure#check_align_retires` 归回真正实现的 T04）、`arch_impact`（T03→T04）、`impact_points`（T03 独占，避免新模块图内 `E_OWNER_DUPLICATE`），核对 `drawing_arch_pin`（T02）；③ 非 `src/` 路径落入任务级声明：`docs/capability-baseline.json` 进 T01–T04 `writes`，`docs/DRAWING-CODES.md` 与 `tests/test_code_capability_trace.py` 由 T01 经 `declarations.owners`（`L1680-L1683`）+ `writes`/`modified`（`fields: ["FROZEN_BASELINE_DIGEST"]`）承接，T06 `skills/**`/`docs/WORKER.md`/`docs/TODO.md` 进 T06 `writes`；④ 合并 `OWNERS` 后 `ownership.declaration_issues` 对 T01–T06 为 0 错。 | `07-drawing-check.out` 诚实暴露 4 条跨图 `E_OWNER_DUPLICATE`（`DRW-0008` 缺 `arch_register`/`arch_clock`/`arch_evidence` 移交，`DRW-0016` 缺 `review_checks` 移交），待督导在注册前于原图补齐移交。 |
| **P1-3** | T3 `@1→@2` 写权与 `--pair` 步 | ① 在 `drawings/DRW-0022.md:2112-2115` 为 T03 补 `declarations.writes` 授权 `arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json`；② 在 `drawings/DRW-0022.md:1961-1980` 将 `{python} -m codist.impact_cone check --pair PRD-0001.rev35__ARCH-0001.rev26` 拆成独立步骤 `C-03` 与 `expected` `X-02`（`L1998-L2003`），全局 `check` 保留为 `C-04`/`X-03`。T0 本身仍保持 `codist/impact@1`，未伪造 `cone`。 | 无（T3 施工时执行）。 |
| **P1-4** | T6 ARCH27 候选稿被禁 | ① 收缩 `drawings/DRW-0022.md:1353-1366` 的 `forbidden`：用 `arch/ARCH-0001.rev[0-9].md`、`arch/ARCH-0001.rev1*.md`、`arch/ARCH-0001.rev2[0-6].md` 替换宽泛的 `arch/ARCH-0001.rev*.md`，放行 `arch/ARCH-0001.rev27.md`，仍禁止改 `arch/ARCH-0001.md`、旧快照、`REGISTRY`、`ratchet*` 与 `ledger/**`；② 在 T06 `deliverables`（`L2960-L2977`）与 `declarations.created`（`L3003-L3007`）增加独立候选稿 `arch/ARCH-0001.rev27.md`（要求六模块真实 `file:line`）与只降不升对照产物 `dispatch/DRW-0022/T06/ratchet-diff.md`。 | 正式 `ARCH-0001.md`/快照/基线/REGISTRY/账本仍由督导经官方 CLI 落盘。 |
| **P1-5** | T6 12 道终验缺命令 | 在 `drawings/DRW-0022.md:2663-2820` 按设计 §3 T6 逐道写入全部 12 道终验（`C-10..C-23` 共 14 条真实命令与 `expect_exit: 0`，第 7 道拆 `C-16` `impact check` + `C-17` `impact_cone check`，第 11 道拆 `C-21` `portability check --all` + `C-22` `ledger verify --full`）；配套登记 `EP-12..EP-20`（`L535-L684`）与 `W-35..W-43`（`L1200-L1334`），`X-01..X-09`（`L2835-L2888`）分道绑定对应 `run`，不再用一条 `impact_cone check` 冒充全仓 12 道。 | 无（T6 施工时执行；T0 不跑全量测试）。 |
| **P1-6** | 负例代绑（未来码→当前码） | 逐条清理 `drawings/DRW-0022.md:688-1334` 全部代绑：`W-01` 改为非法日历双锚真实触发 `E_FIELD_OUT_OF_RANGE`、`W-06` 改为未登记 `legacy_schema` 版本（如 `@99`）真实触发 `E_SCHEMA_UNSUPPORTED`（移除把 `E_LEGACY_TASK_MODIFIED` 填成 `E_SCHEMA_UNSUPPORTED` 的代绑）、`W-07` 改为未知/禁用键真实触发 `E_FIELD_UNKNOWN`、`W-11`/`W-21`/`W-31` 改为未登记码真实触发 `E_WIRING_NEGATIVE_CODE_UNKNOWN`、`W-15` 改为 `diff_sha256`/证据不符真实触发 `E_IMPACT_EVIDENCE`、`W-18` 改为缺有效记录真实触发 `E_IMPACT_HOLD`、`W-19` 改为 `retires` 为空/未知谓词/`literal` 长度 <3 真实触发 `E_FIELD_OUT_OF_RANGE`、`W-22`/`W-34` 改为未满足收口前置真实触发 `E_MILESTONE_NOT_READY`；8 个未来新码仅保留在对应 AC 与任务判据中，同步更新 §5（`L73-L78`）。 | 8 个未来新码待 T01–T04 登记进码表后再可复核绑定。 |
| **P1-7** | REQ-155 谓词写成“四项必填” | 修改 `prd/PRD-0001.md:1922` 为“闭集加 align，`declarations.retires` 非空且每项只取四种可解析谓词之一，注册豁免目标 AC 可达、收口时所列项全部成立”，同步 `AC-181`（`prd/PRD-0001.md:4883`）；确认 `reqdiscuss/codist/2026-11-21-m7b-impact-alignment.md:27-28` 已一致（无需改写讨论锚点，保留 `claims.json` 全部摘要）；重算并全链同步下游哈希：`prd_hash` → `5cdc9d62...`（`arch/ARCH-0001.md:6,830`、`docs/MILESTONES.draft.md:32,111`、`drawings/DRW-0022.md` 全处）、`arch_hash` → `631fe301...`（`arch/impacts/...rev26.json:85`、`docs/MILESTONES.draft.md:32,405`、`drawings/DRW-0022.md`）、`diff_sha256` → `498eb81e...`（`arch/impacts/...rev26.json:101`）、`drawing_hash` → `f222293b...`（`dispatch/DRW-0022/dry-run.md:3-4`）。 | 无。 |

## 2. P2 逐条闭环（5 / 5）

| 编号 | 缺陷 | 修法与落点（`file:line`） |
| --- | --- | --- |
| **P2-1** | 注册命令与评审门错误 | 修正 `dispatch/M7B/T0/draft-report.md:53-60` 与 `drawings/DRW-0022.md:88`：移除不存在的 `codist.drawing register`，改为正式入口 `python -m codist.drawing check drawings/DRW-0022.md --stage full`，并逐项列明 PRD rev35、ARCH rev26、Milestones M7B（`src/codist/milestones.py:589` 独立评审记录门）与 DRW-0022 rev1 的督导评审记录与确认步骤。 |
| **P2-2** | 未留证检查写成实测通过 | 在 `dispatch/M7B/T0/draft-report.md:3` 将状态改为 `STATUS: blocked`；§2 拆为 `2.1 原始命令实测`、`2.2 静态核对`、`2.3 待督导验证与阻断项`（`L26-L62`），不再把目标对 `impact@1` 校验或干跑写成实测通过。 |
| **P2-3** | 基线与 claims 计数不准 | 在 `dispatch/M7B/T0/draft-report.md:13-14`、`L23`、`L61` 按实数写明：`docs/anchors.baseline.json` 相对 HEAD **+66 新增 / 0 删除**（61 历史回填 `L843` 起 + 5 M7B `L1087` 起，共 373 锚点，未删旧锚点）；`reqdiscuss/codist/claims.json` 本轮新增 24 条 + 历史 `2026-11-15-m7-worker` 回填 **32** 条（修正原“39 条”误报，共 1359 条）；另注明派工前已有的 `docs/TODO.md:1101` 差异。 |
| **P2-4** | impact `rationale` 与 ARCH 不一致 | 修正 `arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json:112` 为“组件 ID 无增删，但 `spec-arch` 与 `gates` 两个组件的需求认领（`req_refs`）有修改（新增认领 REQ-153..157）”，保留 `@1` schema、工具定义 `diff` 结构与真实 `affected`。 |
| **P2-5** | `.out` 命令头含本机绝对路径 | 重新执行全部 7 条文档/契约检查命令并重写 `dispatch/M7B/T0/run/01..07-*.out`，命令头统一记录为稳定占位符 `CMD: python -m codist.<模块> ...`，保留真实 stdout/stderr 与 exit code；已静态扫描 7 份文件确认零本机用户目录与解释器绝对路径残留。 |

## 3. 7 条文档/契约命令实测汇总

| # | 输出文件 | 命令头 | Exit Code | 摘要 |
| --- | --- | --- | ---: | --- |
| 1 | `dispatch/M7B/T0/run/01-sources-check.out` | `python -m codist.sources check --prd prd/PRD-0001.md` | **0** | 通过 |
| 2 | `dispatch/M7B/T0/run/02-claims-check.out` | `python -m codist.claims check --prd prd/PRD-0001.md --strict` | **0** | 通过（0 findings） |
| 3 | `dispatch/M7B/T0/run/03-prd-check.out` | `python -m codist.prd check prd/PRD-0001.md` | **2** | 146 条（未签字 + rev34 基线 pin + 117 历史 + 27 warn） |
| 4 | `dispatch/M7B/T0/run/04-arch-check.out` | `python -m codist.arch check arch/ARCH-0001.md` | **2** | 1 条：`E_ARCH_PRD_MISMATCH /prd/rev` |
| 5 | `dispatch/M7B/T0/run/05-milestones-check.out` | `python -m codist.milestones check` | **2** | 1 条：`E_MS_PRD_MISMATCH /prd/rev` |
| 6 | `dispatch/M7B/T0/run/06-plan-check.out` | `python -m codist.plan --check` | **2** | 1 条：`E_PROGRESS_STALE` |
| 7 | `dispatch/M7B/T0/run/07-drawing-check.out` | `python -m codist.drawing check drawings/DRW-0022.md` | **2** | 17 条 = 13 上游/签字前置 + 4 条跨图 `E_OWNER_DUPLICATE`（`arch_clock`/`arch_evidence`/`arch_register` vs `DRW-0008`，`review_checks` vs `DRW-0016`）；结构/接线/负例/strict AC 可达均 0 错 |
