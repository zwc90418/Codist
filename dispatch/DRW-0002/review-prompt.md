# DRW-0002 独立评审任务书（双路：codex / 1 路 DSH）

> 评审对象：`drawings/DRW-0002.md` **rev10**（`drawing_hash = 8b70745097aebc4535bd9364be82a48bc53788361b0aa660229532e8b97eab16`，账本 seq 56）。
> **不要评 rev3–rev9**：rev9 是 rev8 之后的前滚稿（已注册，seq 55），rev10 是它的重签稿（先做了独立干跑，再签）；评审入口请写死 rev10 的 hash。
> 上一轮双路（codex/DSH）对 rev8 报的 6 条 p1 + 4 条 p2 已合并成 11 条必改项并进入 rev9/rev10；本轮只判 **rev10 是否把这 11 条修对、有没有新洞**。claude 本轮不参与。
> 本轮授权口径已变：PRD 已是 **rev11**（`975fdf07…`）——AC-78 的写权改成「`path_prefix` **且**该图 `modules` 声明」，`authority_of` 只作引用；AC-72 的 L1 新增 AC 级延后（`docs/closure/<里程碑>.json` 的 `ac_deferred[]`，有记录计入覆盖但不算已验证）。凡与这两条冲突的旧说法，一律按 rev11 判。
> 已知并已登记的缺口（不要当新发现，但要判处置是否成立）：`AC-29` 移交 DRW-0001 rev24（DEC-11）；`AC-02`→M5、`AC-61`→M3 的 `ac_deferred` 由督导在收口时写（不归本图任何任务）；`.tmp-secret.txt` 的删除由 operator 完成、轮换收据仍缺（DEC-05）；干净副本 12 条测试失败与 `docs/PROGRESS.md` 过期留给 rev24。
> 只读评审：不许改仓库任何文件、不许跑任何写操作、不许改图纸/PRD/账本。

## 必读

1. `AGENTS.md`（四条硬规矩）
2. `prd/PRD-0001.md`（**rev11**，61 REQ / 80 AC；重点 AC-72/AC-77…80 与 REQ-56/60/61）
3. `docs/MILESTONES.draft.md` 与 `docs/plan.milestones.json`（M1 = 32 条 REQ）
4. `drawings/DRW-0002.md`（本图，3880 行）
5. `drawings/DRW-0001.md`（rev23，两路评审判「不能收」）
6. `dispatch/DRW-0002/review-rev8-codex.md`、`review-rev8-dsh.md`（上一轮 p1/p2 原文）
7. `reqdiscuss/codist/2026-10-23-closure.md`（#21 写权、#22 AC 级延后：本轮两条授权的来历）
8. `dispatch/M1-CLOSE/issue-inventory.md`（当前问题清单）
9. `drawings/DRW-0001.rev23.json`（旧图机器块，用来比对跨图属主）

## 判四件事

1. **合同自洽**：机器块 schema；每条 C-xx 有且只有一条可复跑命令与 `expect_exit`；每条 AC 被某个任务的 `traces.ac_refs` 引用且在同一张图里被认领；wiring / entrypoint 闭合；`declarations` 合法（闭集、属主派生、OWNERS、`created` / `modified` 的新判定）；**写权是否严格等于「`path_prefix` + 本图 `modules` 声明」**。
2. **覆盖**：M1 的 32 条 REQ 是否每条都被 DRW-0001 或 DRW-0002 的 scope 认领；0002 的 `scope.req_refs` 与任务 `traces.req_refs` 是否一致；有没有把 M2/M3 的 REQ 混进来。
3. **001 能否 close**：0002 完工 + 001 rev24（重钉 **rev11**、修 rev23 的 5 条 p1）之后，M1 还差什么才能过 REQ-56 的 L0/L1/L2；`milestone.closed`（DRW-0003）是否仍是硬依赖；请**具体列出"001 仍然无法 close"的项**。
4. **设计风险**：跨图符号重叠（`authority_of` 只作引用后是否真的不再授予写权）、自举例外是否只对「本图本 rev 的 `capability_ref` 字符串等式」生效、码表扩容、18 个模块超过 REQ-27 的 15、`.tmp-secret.txt` 处置、AC-65 干净环境复跑。每条给出"可接受 / 必须改"与处置建议。

## 输出格式（中文，直接给正文）

1. 结论一行：**能派 / 不能派** + 一句理由。
2. findings 表：`| # | severity(p1/p2/p3) | 位置 file:line | 现象 | 依据 | 建议修法 |`。
3. 最后回答：**如果只能改三处，改哪三处**。

判据只认仓内可复核的事实（文件、行号、命令、退出码）；"计划检查"不算检查。
