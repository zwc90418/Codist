# M6 Review 梳理稿可否直接做需求讨论文档（评估，2026-11-11）

对象：`docs/M6-REVIEW-REQUIREMENTS.md`（947 行，来源 `review_REQ.txt` + session-acb49c90）。
对照：`prd/PRD-0001.md` rev29（123 REQ）、`docs/plan.milestones.json`、`reviews/`、`src/codist`。

## 结论

**可以做，但不能直接拿。** 它是**设计梳理稿**，不是需求讨论稿；要变成
`reqdiscuss/codist/…` → PRD，需要三步改造：切锚点、拍板 9 个决策、把设计细节下沉。
另有 **3 处硬冲突**（REQ-108/15-18/19）和 **4 处事实漂移**必须在动 PRD 前处理。

## 一、核对通过的数字

| 梳理稿声明 | 现状 | 判定 |
|---|---|---|
| M6 现有 24 条 | `requirement_milestone` 里 M6 = 24 条，清单逐条一致 | ✅ |
| 19 条评审债 | `reviews/REVIEW-DEBT.json` items = 19 | ✅ |
| 36 份占位 | `*.placeholder.json` = 36 | ✅ |
| PRD rev29 | `revision: 29`，123 REQ / 148 AC | ✅ |
| M6 `to_state` 现文 | 与梳理稿 §15.3 引用一致（accepted / 争议三段） | ✅ |
| 没有 `codist.review` | `__main__.FORWARD` 只有 `review_debt` | ✅ |

## 二、事实漂移（不致命，但不能带进 PRD）

1. **“14 份 review@1 / 50 份历史”**：实际 `review@1` = 9 份、`prd-review@1` = 4 份、
   `review-debt@1` = 1 份、占位 36 份（合计 50 个 JSON 文件）。份数口径要统一写。
2. **“75 条拆分”已过期**：75 是 rev22 的数字；rev28 已降到 42、rev29 是 41。
   M6 要裁决的是 **41 条**，不是 75 条（D8 的数字要改）。
3. **“REQ-112–116 留 M6”**：这 5 条的机器（cases 校验、收口逐 case 执行、pin）已在 M5/M5B
   落地并被 M5B 收口用过（35 条 case 实跑）。M6 只剩 **AC-141 一类残项**，不能按“5 条新工作”计。
4. **“4 份 prd-review@1”** 里 rev27 那份没有 `schema` 字段（unparsed 1 份），历史兼容清单要含它。

## 三、与现行 PRD 的 3 处硬冲突

1. **REQ-108 末尾**：“本轮不做评分、p0–p3 与 accepted 状态机。”
   而 M6 的核心就是 p0–p3。梳理稿 C3 写“必须撤”，但这是 **PRD 语义改动**（rev30 必须动 REQ-108），
   不是 `plan.milestones.json` 能解决的。
2. **草稿第 5 条 vs REQ-15/18**：草稿要求“P2 以上阻塞派工”；现行 REQ-15 写“p2 记收口债务”、
   REQ-18 写“p2 是收口债务清单，只能被修或被 operator.override”。梳理稿 D2(c) 站 REQ-15/18 一边，
   **改的是草稿的意图**。这两条只能二选一，必须 operator 拍板：
   - 选 D2(a)：改 REQ-15/18/57（PRD 升版）。
   - 选 D2(c)：草稿第 5 条按“债 + locus + repair 放行”写进 PRD。
3. **通道预算**：REQ-19 写“评审 ≤6 次或 15 分钟”；草稿写“1–5 组 + 15m/1h/3h 退避”。
   梳理稿 D6(b) 把它拆成“单次预算 + `retry_after`（调度归 M7）”，但 REQ-19 原文没有 `retry_after`，
   需要新 REQ 或改 REQ-19；“三通道”与“至多 5 组”也要统一成“通道 × 供应商 × 模型”的组口径。
4. **附带的命名冲突**：REQ-17 的代码评审校验器也叫 `codist.review check`；M6 的制品评审占用同一模块名，
   M8 会撞车。要在 REQ 层先定：制品 `codist review`，代码评审到 M8 再定子命令/模块名。

## 四、结构问题（为什么不能直接搬进 reqdiscuss）

- 947 行、90 个 `#` 标题、17 章 + 3 附录；其中 §0/§1.3/§2/§13/§14/§15/§16/§17/附录 A-C
  是**设计与决策记录**，不是需求。
- reqdiscuss 的每个 `##` 都是一个锚点，要有判定（`prd`/`to_prd`/`out_of_scope`）和真实 REQ 目标；
  直接搬会把“单份 ≤64 KB”“码表 17 个”“finding 指纹”这类契约细节写进 PRD，PRD 会失去可判性。
- 梳理稿自己第 4-6 行也写了“不能把本文件直接当输入”。

## 五、需要补进 PRD 的新 REQ（RUN5 结论 + 缺口）

- **N1 技术选型只认显式声明**：`E_TECH_SUBSET` 不得从 `do`/`expect` 散文抽词，只比对图纸/任务
  显式声明的 tech 集合（RUN5 实测 143 条误报来自 21 个普通词）。
- **N2 created 文件免方法级 AST**：`E_CREATED_COVERAGE` 的方法级判据只对已存在的测试文件生效；
  本图 `created` 覆盖、尚未创建的文件按 AC case 绑定判，AST 留给实现门（RUN5 实测 79 条全被此卡死）。
- **N3 `@7` 生效点提升**：`MIN_REGISTERABLE_SCHEMA=7`、16 个测试文件 27 处 `@6` 夹具迁移、
  skill 教 `do/intent/expect` 与 `produces|infrastructure`；存量 `@6` 图不回溯。
- **N4（验收口径）**：无实现沙箱中的图纸评审不得要求 AST/运行证据，只能判声明完整性。

## 六、建议的改造路径

1. 保留 `docs/M6-REVIEW-REQUIREMENTS.md` 作为设计输入（等同 `REVIEW.draft.md` 的地位），不进 `reqdiscuss/`。
2. 新写 `reqdiscuss/codist/M6-review.md`，切 **12–14 个需求锚点**：
   工具与命令面 / 三轴 / 输入包与 coverage / PRD baseline / PRD delta+五档 / ARCH 双线 /
   里程碑 / 图纸 / findings 与统一门禁 / argue 占位 / 通道 / 接入面 / 历史与债务 / @7 与静态规则修正。
3. 每个锚点写“行为 + 拒绝码 + cases”，设计细节引用梳理稿章节号，不复制表格。
4. 过 `sources` 覆盖门 → PRD rev30（改 REQ-15/18/19/108，新增 N1–N4 与评审 REQ）→
   `plan.milestones.json` rev21（M6/M7/M8 重排）。

## 七、需要 operator 拍板（最小集）

- **D1** 24 条怎么切：(a) 5→M8、2→M7、17 留（建议）/ (b) 24 全留。
- **D2** P2 怎么挡：(a) 严格阻塞（改 REQ-15/18/57）/ (b) 只记债 / (c) 债 + locus + repair 放行（建议）。
- **D4** 四类是否都进 M6：(a) 全进（建议，收口每条 baseline+delta 各一）/ (b) 先 PRD+图纸。
- **N** 是否采纳 N1–N4（建议采纳，RUN5 有 222 条误报为证）。
- 其余 D3/D5–D9 可跟随建议，若你只回“D1–D9 按建议 + N 采纳”，我按建议一次做完。
