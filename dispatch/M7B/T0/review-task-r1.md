# M7B T0 草稿只读评审（r1）

你是只读评审者。仓库 `F:\codist`。**不要修改任何文件，不要运行可能挂死的全量测试套件，不要改 Git。**
只评审 T0 草稿是否足以进入督导注册；不要替 worker 修。

## 输入

- 设计：`docs/M7B-IMPACT-ALIGNMENT-DESIGN.md`（Rev5）
- T0 合同：`dispatch/M7B/T0/prompt.md`
- T0 回执：`dispatch/M7B/T0/draft-report.md`（若缺失，直接记 P1）
- 证据：`dispatch/M7B/T0/run/*.out`
- 草稿：`reqdiscuss/codist/2026-11-21-m7b-impact-alignment.md`、`reqdiscuss/codist/coverage.json`、`reqdiscuss/codist/claims.json`、`docs/anchors.baseline.json`、`prd/PRD-0001.md`、`arch/ARCH-0001.md`、`arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json`、`docs/MILESTONES.draft.md`、`drawings/DRW-0022.md`、`dispatch/DRW-0022/dry-run.md`
- 当前事实：`ledger/current.jsonl`（只读）、`prd/REGISTRY.json`、`arch/REGISTRY.json`、`docs/plan.milestones.json`、`drawings/REGISTRY.json`

## 必须核对

1. **写集越界**：worker 是否碰了 `src/codist/**`、`tests/**`、`ledger/**`、`prd/REGISTRY.json`、`arch/REGISTRY.json`、`drawings/REGISTRY.json`、`reviews/**`、`docs/plan.milestones.json`、`arch/ratchet*` 或 Git。用 `git status --short` 与文件内容核对；草稿写集之外的真实修改记 P0/P1。
2. **PRD**：
   - `REQ-153..157` 连续、每条都有规范句与 `source_refs`；`AC-179..183` 各一条 `cases` 型；编号未撞旧 ID。
   - `REQ-66/126/129` 的修订与设计语义一致，不是“只加一句注释”。
   - `coverage.json`/`claims.json`/`anchors.baseline.json` 没有删旧锚点；新锚点已判定；`sources check`/`claims check --strict` 的原始输出与 exit code 一致。
   - 不得把尚未存在的测试写成已通过；AC 的“交付后生效”必须显式。
3. **ARCH**：6 个 planned 模块名称/层/归属/`target_state` 与设计一致；组件 `req_refs` 认领 153..157；`ADR-018` 有决策与推翻条件；rev25 的 ratchet marker 原样保留；没有把 planned 写成 existing 或伪造 `file:line`。
4. **计划草稿**：M7B 在 M7 后、M8 在 M7B 后；`REQ-153..157 → M7B`；target/derived 12；没有直接改 `docs/plan.milestones.json`。
5. **DRW-0022**：`@7`、rev1、M7B、钉 PRD35/ARCH26；T1–T6 覆盖设计六任务；10 个测试侧路径逐字齐全；默认严格门未使用 `--no-strict`；T3 的 `@1→@2` 升级写入 T3 写集/任务；T6 的 12 道终验/教学债在图中可追踪。
6. **影响面记录**：必须是 `codist/impact@1`，不是 `@2`；字段/证据与当前 PRD/ARCH 实际差异一致；T0 不得替 T3 伪造 `cone`。
7. **证据真实性**：`run/*.out` 存在且 exit code 与报告一致；命令是合同里列的；失败没有被报告写成通过；`draft-report.md` 没有 `STATUS: done` 冒充已评审/已注册。
8. **T0 能否注册**：若草稿本身可通过，但注册前还缺 codex 评审记录/确认，指出“这是督导步骤，不是 worker 伪造”。若发现阻断，给出最小修法。

## 输出

只写最终答案；按 severity 分组，逐条给 `file:line`、证据、为何是问题、最小修法。P0/P1 必须明确；没有则写 `P0=0 P1=0 P2=n P3=n`。不要写“建议重构”这类无落点意见。
