# M8b 出图前检查（2026-11-23T22:10+08:00，督导）

> 依据 `AGENTS.md`「进入新阶段或开始一份新设计之前，先看一遍现有的 TODO 与缺口清单」。
> 本文件是 M8b（评审报告与透镜、code-bundle、骨架与教学卡）出图前的缺口对照表：
> 哪几条被这张图覆盖、哪几条明确不做、哪几条顺延到哪个里程碑。**没写清的项不算顺延，算漏项。**

## 1. M8 顺延债（`docs/TODO.md` §「M8 前瞻与 M7B 顺延债」五条）

| 债号 | 现状 | 本轮处置 |
|---|---|---|
| `M8-RATCHET-BASELINE` | 未做：`arch/ratchet.json` 仍是旧基线，13 个模块仍 `planned` | **M8 收口前置**：M8b 完工后一次 ARCH rev30（13 个 planned→existing + 收紧基线 + `grant.recorded`）。不在 M8b 图内，图内不碰 ARCH |
| `M8-CHANNEL-ADAPTER` | **已由 M8a T02 交付**（`src/codist/channel_adapter.py`：两方法协议、串行探针、退避、三通道离线回放） | 关闭，写进 M8 收口证据 |
| `M8-NEXT-ALIGN` | **未做**：`codist.next` 里没有 `align` 阶段选择（T07 只做到 worker 侧 `kind:align` 路由与 `BLOCK_ROUTE_MISMATCH`） | **并入 M8b 闭环外的收口批**（小改 `next`+测试），不占 M8b 五模块；owner=supervisor，due=M8 收口前 |
| `M8-SUITE-RUNTIME` | 1202s → **1150s / 3542 例**（本轮实测），无恶化 | 关闭（观察项留档） |
| `M7B-DRW0022-PROSE` | 未做（纯散文，不阻塞） | 顺延 2026-12-31（owner=supervisor） |

## 2. 我在 M8a 记下的两笔 P2（到期=M8b 出图时）

| 债 | 影响 | 处置 |
|---|---|---|
| `plan.active` 不看 `drawing.activated` | PROGRESS §1/§5 仍指向 DRW-0001，M8a 完工在首段看不出来 | **M8b 图外收口批**：改 `plan_model.fold` 的 active 选择（优先已激活图），补测试；owner=supervisor |
| 图纸 amend 后 task 事实按 `object.rev` 失效 | 每次 amend 都要重绑在办任务，易漏 | 已写进 OPS-LOG §15；根治（task 事实与 revision 解耦）风险大，**顺延 M9**（与 REQ-169 的投影改造一起），owner=supervisor |

## 3. 全量套件的 17 条红（施工期已红，非本轮新增）

分三桶，全部在 **M8 收口批**处理，不塞进 M8b 图的验收：

| 桶 | 条目 | 处置 |
|---|---|---|
| A 派生文件过期（可机械重生成） | `arch/REGISTRY` 缺 rev29、评审债枚举、`gate_liveness c5`、`slice_digest_backfill c5`、`m6_check_adds_no_prd_resigned` | 收口批按各自工具重生成并提交 |
| B 历史快照断言（要按现实更新） | `test_real_root_enters_m8_drawing_after_m7b_closed`、`test_each_entrypoint...`/`first_line...`、`capability` 393 基线、`code_capability_trace` 四项 | 收口批更新期望值（**只改断言口径，不放宽校验**） |
| C 真缺口 | `test_current_prd_block_is_operator_signed`/`every_prd_revision_confirmed`（历史签字面）、`historical_records_are_consumed...` | 收口前逐条判：能补证据的补，不能的写清为什么 |

**收口批新增两条**（本轮出图/施工期间发现，不属于 M8b 图）：

| 项 | 事实 | 处置 |
|---|---|---|
| `M8-DRAWING-LIST-BLOCK` | `drawing.check_file` 的 `--stage list` 分支没有像 `--stage full` 那样用 `run_with_reason(None, block, …)` 包 `validate_machine`，影响面 gate 拿到 `block=None`，于是**首签候选稿在 list 阶段必然假红** `E_IMPACT_HOLD` / `E_ALIGNMENT_REQUIRED`。证据：直接调 `arch_impact.check_hold(..., block=<候选块>)` 返回 `[]`；DRW-0023 rev10 已注册稿同样只在 list 分支出现这两条 | 收口批修 2 行 + 回归测试；`drawing.py` 正压在棘轮基线 1473 行，必须与 ARCH rev30 的 `grant.recorded` 一起加审批上限，不能先斩后奏 |
| `M8-NEXT-ALIGN` | 见 §1 | 收口批（`next` + 测试） |

## 4. 评审债

`reviews/REVIEW-DEBT.json` 27 条、未清 1 条：`DRW-0023` rev10 仍是 `placeholder`（M8a 凭干跑注册）。
M8b 注册时同样会有占位；两条的正式图纸评审 owner=supervisor，due=2026-12-31。

## 5. M8b 图的范围（本图覆盖）

| 模块（ARCH rev29 `planned`） | 层 | 需求 / 验收 |
|---|---|---|
| `code_bundle` | service | `REQ-159` / `AC-185`（c1 清单可重建、c2 受审字节变即 stale） |
| `review_lenses` | domain | `REQ-12` / `AC-18`（c1–c5）、`REQ-13` / `AC-19`（未确认清单硬阻塞） |
| `arch_rubric` | domain | `REQ-158` / `AC-184`（c1–c5 五条护城河只约束 type=arch） |
| `review_report` | service | `REQ-14` / `AC-20`+`AC-21`、`REQ-16` / `AC-23`、`REQ-17` / `AC-24`+`AC-25` |
| `teaching_cards` | service | `REQ-166` / `AC-192`（c1 骨架、c2 卡片 60 行与安全阀） |

**AC 的验收命令由 PRD 钉死**（例：`AC-18` 五条 case 分别指向
`tests.test_review_lenses.ReviewLenses.test_*`，`AC-23` 是
`{python} -m codist.review check reviews/RV-0007 --blast`）。图里的步骤/断言必须逐条对上这些命令。

**已知硬点**（写进图的风险段）：
1. `AC-23` 的命令今天跑不通：`codist.review check` 没有位置参数、也没有 `--blast`；
   `reviews/RV-0007` 也不存在。→ M8b 必须补 CLI 形态，并由督导先放一份 `reviews/RV-0007` 静态夹具
   （`reviews/**` 在 worker 禁止写集里，督导造夹具、worker 只实现判定）。
2. `AC-184` 要求既有 45 份 @2 报告按原字节回放结论不变 → 新透镜只能约束新报告，不能改历史判定。
3. `AC-192` 的 60 行限只管 `worker/*.md`，`skills/**` 原限不变（`doctor` 两套口径）。

## 6. 明确不做（本图）

- `L3`/`L4` 账本投影（`REQ-169`，M9）；
- 督导 tick / 预算 / 会话交接（M9）；
- ARCH rev30 与棘轮基线（M8 收口批，图外）；
- `plan.active`、`next` 的 align 阶段、17 条全量红（M8 收口批，图外）。

## 7. 出图前置（都已成立）

- PRD rev37 已注册（169 REQ / 195 AC）；ARCH rev29 已注册（13 planned）；里程碑已确认（含 M8）；
- 影响锥：`arch/impacts/PRD-0001.rev37__ARCH-0001.rev29.json` 存在；注册新图前要把 `DRW-0024` 加进
  `affected.drawings`（`widen_impact.py` 会做），否则 `E_IMPACT_PRD_FLOOR`。
