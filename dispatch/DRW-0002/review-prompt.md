# DRW-0002 独立评审任务书（三路：claude / codex / 1 路 DSH）

> 评审对象：`drawings/DRW-0002.md` **rev7**（`drawing_hash = 7c0d88e58da98530dc28528a081426a260b39fedd720008ef4305ec38598efb7`，账本 seq 51）。
> **不要评 rev3/rev4/rev5/rev6**：它们是注册后又被改的废稿，冻结在账本里；评审入口请写死 rev7 的 hash。
> 上一轮三路（codex/DSH/claude）对 rev5 的 10 条 p1 已进入 rev7；本轮只判 rev7 是否把这些修对、有没有新洞。claude 本轮不参与。
> 已知并已登记的缺口（不要当新发现，但要判处置是否成立）：`AC-29` 移交给 DRW-0001 rev24（DEC-11）；`AC-02` 的 machine 半在本图、人工半在 `dispatch/M1/manual.jsonl`（DEC-12）；`.tmp-secret.txt` 的删除与轮换是 operator 动作（DEC-05）；干净副本 12 条测试失败与 `docs/PROGRESS.md` 过期留给 rev24。
> 只读评审：不许改仓库任何文件、不许跑任何写操作、不许改图纸/PRD/账本。

## 必读

1. `AGENTS.md`（四条硬规矩）
2. `prd/PRD-0001.md`（**rev9**，61 REQ / 80 AC，重点 REQ-37/41–46/49/51–55/59–61 与 AC-72…80）
3. `docs/MILESTONES.draft.md` 与 `docs/plan.milestones.json`（M1 = 32 条 REQ，M2 = 8，M4 = 8）
4. `drawings/DRW-0002.md`（本图，3073 行）
5. `drawings/DRW-0001.md`（rev23，两路评审判「不能收」）
6. `dispatch/DRW-0001/review-rev23/reviewer-1.md`、`reviewer-2.md`（rev23 的 p1 原文）
7. `reqdiscuss/codist/2026-10-23-closure.md`（#04–#13、#20：REQ-56…61 的来历与归属）
8. `dispatch/M1-CLOSE/issue-inventory.md`（当前问题清单）
9. `drawings/DRW-0001.rev23.json`（旧图的机器块，用来比对跨图属主）

## 判四件事

1. **合同自洽**：机器块 schema；每条 C-xx 有且只有一条可复跑命令与 `expect_exit`；每条 AC 被某个任务的 `traces.ac_refs` 引用且在同一张图里被认领；wiring / entrypoint 闭合；`declarations` 合法（闭集、属主派生、OWNERS、`created` / `modified` 的新判定）。
2. **覆盖**：M1 划分的 32 条 REQ，是否每条都被 DRW-0001 或 DRW-0002 的 scope 认领；0002 的 `scope.req_refs` 与任务 `traces.req_refs` 是否一致；有没有把 M2 的 REQ 混进来。
3. **001 能否 close**：0002 完工 + 001 rev24（重钉 rev9、修 rev23 的 5 条 p1）之后，M1 还差什么才能过 REQ-56 的 L0/L1/L2；`milestone.closed`（DRW-0003）是否仍是硬依赖；请**具体列出"001 仍然无法 close"的项**。
4. **设计风险**：跨图符号重叠（0002 与 0001 rev23 同时指向 `drawing#main`、`scope_drift#check`、`dsh_bridge`）、`@1` 自举（第一张用 owners/decisions/checklist 的图正是 AC-77 要拒的形态）、码表 48→约 65、18 个模块超过 REQ-27 的 15、`.tmp-secret.txt` 的处置（它**未被 git 跟踪**，只在工作树里）、AC-65 干净环境复跑。每条给出"可接受 / 必须改"与处置建议。

## 输出格式（中文，直接给正文）

1. 结论一行：**能派 / 不能派** + 一句理由。
2. findings 表：`| # | severity(p1/p2/p3) | 位置 file:line | 现象 | 依据 | 建议修法 |`。
3. 最后回答：**如果只能改三处，改哪三处**。

判据只认仓内可复核的事实（文件、行号、命令、退出码）；"计划检查"不算检查。
