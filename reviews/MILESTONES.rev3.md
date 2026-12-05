# 评审记录：里程碑划分 rev3（PRD rev13 之后）

> 规则：`docs/M2-EXECUTABILITY-DESIGN.md` §3.7.4。里程碑属"可一次性委派督导签收"的一类（operator 2026-11-01 澄清），所以授权来源是那份委派，不是逐版确认。

## 1. 机器校验

| 检查 | 结果 |
|---|---|
| `{python} -m codist.milestones check docs/MILESTONES.draft.md` | exit 0 |
| `{python} -m codist.milestones confirm docs/MILESTONES.draft.md` | 已写 `docs/plan.milestones.json`：6 个里程碑，72 条需求；事件 seq 66 |
| `{python} -m codist.milestones check`（落盘 plan） | exit 0 |
| `{python} -m codist.plan --check` | exit 0（`docs/PROGRESS.md` 与派生结果一致） |

## 2. 评审意见

1. **归属完整性**：72 条需求全部有且只有一个里程碑归属；M2 = 18 条（原 8 + REQ-62…71），M4 = 9 条（原 8 + REQ-72），其余四块不变。
2. **切分粒度**：新增的 10 条 M2 需求都指向"图能不能被执行"这一件事（追溯、覆盖、自证、产物闭包），与原有的"图能不能改"（冻结、scope、repair、预算）合为同一阶段的两种失败模式，不另开里程碑。M4 只加一条制品评审，因为它是评审能力的自然延伸（同一批评审者、同一套结论归宿）。
3. **依赖顺序**：M2 → M3 → M4 的串行不变。制品评审（REQ-72）排在 M4 而不是 M2，是因为它要复用 M4 的评审通道与 finding 分级；M2 期间用手写评审记录过渡。
4. **起止状态**：M2 的 `from_state` 改成"全检过了也可能执行不了"，是把 operator 指出的症状写进契约；`to_state` 把"每条判定都有事实支撑"列在前面，收口能力列在后面，因为 REQ-56 只是 M2 的入口，不是全部。
5. **与 PRD 一致**：`prd.rev = 13`、`hash = 956bf6a6…`，与 `prd/REGISTRY.json` 和账本 seq 65 一致。

## 3. 授权来源（会话原文）

- 2026-11-01："里程碑和图纸是可以一次性要求授权督导，由督导根据情况签收确认并注册的"——本次按此委派签收。
- 2026-11-01："没有要改的，同意，确认注册，然后出里程碑"——确认出里程碑这一步。

## 4. 遗留

- M1 的正式 `milestone.closed` 事件仍未写，归 DRW-0003 末任务（REQ-56 实现后补写）。
- `docs/closure/M1.json` 的两条 `ac_deferred[]` 仍是文档事实，收口器落地后由它消费。
