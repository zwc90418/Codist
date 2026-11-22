# M7B T0-FIX：按 astra r1 修 T0 草稿（不注册）

你是 T0 修复 worker。上一轮 T0 草稿已被 `codex gpt-6.2-astra` 审出 **P0=0 / P1=7 / P2=5**；本轮只修这些，**不注册、不签字、不写账本/REGISTRY、不跑 Git、不跑全量测试**。

## 必读

- `dispatch/M7B/T0/review/codex-r1.md`（唯一缺陷清单；逐条闭环）
- `dispatch/M7B/T0/prompt.md`（原 T0 合同）
- `docs/M7B-IMPACT-ALIGNMENT-DESIGN.md`（Rev5）
- 当前 T0 草稿：`prd/PRD-0001.md`、`arch/ARCH-0001.md`、`drawings/DRW-0022.md`、`docs/MILESTONES.draft.md`、`arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json`、`dispatch/M7B/T0/draft-report.md`、`dispatch/M7B/T0/run/*.out`

## 允许写（只这些；其余一律不碰）

- 上述 T0 草稿文件（`prd/PRD-0001.md`、`arch/ARCH-0001.md`、`drawings/DRW-0022.md`、`docs/MILESTONES.draft.md`、`arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json`、`dispatch/M7B/T0/draft-report.md`、`dispatch/M7B/T0/run/*.out`）
- `reqdiscuss/codist/2026-11-21-m7b-impact-alignment.md`、`coverage.json`、`claims.json`、`docs/anchors.baseline.json`（仅在需要同步语义时）
- `dispatch/M7B/T0-FIX/fix-report.md`

**禁区**：`src/codist/**`、`tests/**`、`ledger/**`、`prd/REGISTRY.json`、`arch/REGISTRY.json`、`drawings/REGISTRY.json`、`docs/plan.milestones.json`、`reviews/**`、`arch/grants/**`（督导已另建 grant）、`arch/ratchet*`、Git。不要创建 `report.md`。

## 必须闭环的 P1

1. **影响面 hold（P1-1）**：不要删/缩 `arch/impacts/...rev26.json` 的真实 `affected`。在 `draft-report.md` 和图纸 §5 写明：DRW-0022 注册与 T01–T06 派工由 `arch/grants/GRANT-M7B-T0-T01..T06-2026-11-22.json` 按 operator 授权放行（这些文件已存在，不要改）；并说明 T3 落 `@2`、T4 落 `alignment` 后要复核/撤销。把“回执结论”从“建议直接注册”改成“需先由督导核验 grant 与顺序注册”。
2. **T1–T5 写权（P1-2）**：逐任务核对该任务实际要改的模块/路径与 `architecture.modules[]`、`handover[]`、`declarations` 的写权关系；补齐缺失的 `architecture.modules[]`/`handover[]`/任务级声明，消除 `drawing_codes` 的 T01/T04 交接冲突。不得用 `deliverables` 冒充写权。重点：`arch_register`、`arch_evidence`、`review_checks`、`drawing_arch_pin`、`closure`、`drawing_codes`。
3. **T3 `@1→@2`（P1-3）**：给 T03 补该既有 impact 文件的合法修改/交付声明；把 `impact_cone check --pair PRD-0001.rev35__ARCH-0001.rev26` 写成 T03 的独立步骤/收据命令，而不是只跑全局 `check`。
4. **T6 ARCH27（P1-4）**：为 T06 允许写独立 `arch/ARCH-0001.rev27.md` 候选稿（以及必要的六模块 `file:line` 对照），但正式快照/REGISTRY/ledger 仍由督导写；不要让 `forbidden` 把 T06 的 ARCH27 候选稿一起禁掉。
5. **T6 12 道终验（P1-5）**：按设计 §3 T6 终端清单逐道写进 T06 的 `steps[].run`（第 7、11 道各两条命令）；每道都有真实命令与 `expect_exit`；不得用一条 `impact_cone check` 声称全仓 12 道通过。
6. **负例绑码（P1-6）**：逐条移除“未来码→当前码”的代绑。已有码必须由真正触发它的独立负例绑定；未来码只保留在对应 AC/收口判据，登记后再以可复核方式绑定。至少修 `E_LEGACY_TASK_MODIFIED` 被填成 `E_SCHEMA_UNSUPPORTED` 的那条。
7. **REQ-155 谓词（P1-7）**：把 `prd/PRD-0001.md` 的机器规范句从“四项必填”改成“`declarations.retires` 非空，每项只取四种之一，收口时所列项全部成立”；同步 `reqdiscuss` 与受影响 pin/干跑哈希。

## 必须闭环的 P2

1. 修 `draft-report.md` 的注册命令：`codist.drawing register` 不存在；正式入口是 `python -m codist.drawing check drawings/DRW-0022.md --stage full`（注册由督导/CLI 完成），列明评审记录门。
2. 回执分开“原始命令实测 / 静态核对 / 待督导验证”；没有独立输出的结论不得写成实测通过；`STATUS` 改 `blocked` 或明确 `draft`，不得写成可注册通过。
3. 修正基线/claims 计数：按实际 diff 说明本轮新增 66 条锚点（61 历史 + 5 M7B），不要只写 5；claims 回填按实际数核对，不删旧锚点。
4. 修 impact 记录 `rationale`：组件 ID 无增删，但 `spec-arch` / `gates` 的 `req_refs` 有修改；不得写“无删改”。
5. 重采 `dispatch/M7B/T0/run/01..07-*.out` 时，命令头用 `CMD: python -m ...`（稳定占位符），不要写本机解释器绝对路径；保留真实 stdout/stderr 与 exit code，不手改结果冒充重跑。若无法重采，明确写“本机路径未清除，待督导重采”，不要谎称已合规。

## 验收与回执

- 只跑文档/契约命令，不跑全量测试：`sources check --prd`、`claims check --prd --strict`、`prd check`、`arch check`、`milestones check`、`plan --check`、`drawing check drawings/DRW-0022.md`；失败写真实 exit code。
- 更新 `dispatch/M7B/T0/draft-report.md` 与 `dispatch/M7B/T0-FIX/fix-report.md`；逐条列 P1/P2 修法、`file:line`、剩余项。
- 不注册、不写 `reviews/`、不签 `confirmation`、不碰 grants；完成后回复 `FIX_DONE` 或 `BLOCKED`。
