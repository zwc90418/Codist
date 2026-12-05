# M2 第 5 轮报告（fix-round-2026-11-03b）

> **结论先行**：R1（REQ-71 产物闭包）**已关闭**；R2（DRW-0005 rev3）**已注册但未收口**——注册后 codex 抓到 P1（EP-05 是既有入口换属主），rev3 不可原地改写，需 **rev4 + 新的一条 `operator.override`**，已写 `dispatch/M2/round-2026-11-03b-blocked.md`；R3（文档归零）**已关闭**。
> 基线 `14c15f4`；代码/文档提交 HEAD `260fdeb`（本报告文件另提交）；工作区干净；未 push、未重启 DSH。

## 1. 结果总表

| 项 | 状态 | 关键事实 |
|---|---|---|
| R1 REQ-71 产物闭包 | **关闭** | 新增 `drawing_artifact.py`；8.16 加 5 block + 2 warning 码；01/03 全阶段 CLI 精确码；旧 12 组期望未改；1123 tests OK；codex 5c 能收口 |
| R2 DRW-0005 rev3 | **注册完成，收口未完成** | `@3` rev3、`drawing_hash=df168b59…`；override seq **111**、validated seq **112**；full check `[]`；codex 5d P1（EP-05）未闭合，需 rev4 |
| R3 文档归零 | **关闭** | TODO / 设计 §8 / 设计评审 §5 / HANDOFF 状态段已写实；未动 reqdiscuss 锚点、未重生成 claims |
| 账本 | 110 → **112** | seq108 M2 收口不变；seq111 override；seq112 rev3 注册；无其它事件 |
| 全量测试 | **1123 tests OK** | R1 修复后、R2 注册前后、R3 文档后各跑一次，均 exit 0 |

## 2. R1：REQ-71 产物闭包（已关闭）

- 交付物新增 `produces/consumes/not_consumed`，入口新增 `consumes`；`@1/@2` 出现这些字段仍在结构层报 `E_FIELD_UNKNOWN`，语义不扩。
- 判定：显式/隐式生产者、步骤派生消费者、闭包依赖、同任务步骤证据、unused、trace-without-artifact、`W_ORDER_DECLARED_ONLY`；多生产者改为“至少一个真正可用生产者”，不再互相跳过。
- `E_ARTIFACT_UNUSED` 从设计原文的 warning 升为 **block**（任务书要求 03 必拒），写进设计 §3.8.3；`E_ARTIFACT_UNTRACED` 由 `E_DELIVERABLE_NO_REQ` 承担，写进 §3.8.3。
- 拒绝只看 `severity=="block"`：只有 `W_*` 时仍注册/落盘、CLI 退 0；`E_AC_UNREACHABLE` 严格门仍是 block。
- 四条欠账（隐式 module id 映射、重复生产歧义、`W_ORDER` 覆盖范围、删除 `produces` 可让派生消费静默）写进设计 §3.8.5 与 `docs/TODO.md`，并有回归用例锁边界。

**R1 验收收据（当次实际输出）**

| 项 | 输出 |
|---|---|
| 01 全阶段 CLI `--stage full --require-checks` | exit 2，codes **`['E_CONSUME_OUTSIDE_DEPENDENCY']`**（精确相等） |
| 03 全阶段 CLI | exit 2，codes **`['E_ARTIFACT_UNUSED']`**（精确相等） |
| 有效豁免 | exit 0，codes `[('W_ARTIFACT_UNUSED_EXEMPT','warn')]`，已注册落盘 |
| 不可达 AC（有 `src/`） | exit 2，codes `[('E_AC_UNREACHABLE','block')]` |
| 旧 12 组夹具 | `expected_codes` 一字未改，14 组逐组精确比对通过 |
| 全量 | `Ran 1123 tests in 111.744s / OK`（R1 最终） |

## 3. R2：DRW-0005 rev3（注册完成，P1 仍开）

### 3.1 已执行的事实

- `drawings/DRW-0005.md`：`codist/drawing@3`，rev3，`drawing_hash=df168b594d42988f21dfab4b03e122ca8092cf4408db9b67074d151a2278e352`。
- T01–T04 各补与 PRD `verify.cmd` 同签名的 step（AC-84/88/81/75）；T05 用一条多目标 unittest 真跑 8 条认领 AC；T02 增补 D-02 `drawing_artifact.py`；交付物补 `req_refs`。
- 入口：EP-01 只留 `closure#check`；新增 EP-04（T02，`resolution_by=T04`）与 EP-05（T03），W-04/05/06 改挂新入口。
- `dispatch/DRW-0005/dry-run.md` 追加 rev3 段（缺口 3–9 + 逐条处置）；`reviews/DRW-0005.rev3.md` 记录机器结果、逐条意见、授权来源和注册事实。
- 注册：`docs/PROGRESS.md` 由 `codist.plan --write` 重新生成后一并提交。

### 3.2 override 与账本（授权边界）

| 项 | 值 |
|---|---|
| override seq | **111** |
| actor | `{"role":"supervisor","id":"operator"}` |
| payload | `reason`（T02/T03 认领 AC 与 steps 不一致，上一轮 codex 复审缺陷，只授权本 rev3）、`capability_ref=operator@2026-11-03T13:31+08:00:authorize-DRW-0005-rev3#milestone-override`、`scope={"drawing_id":"DRW-0005","revision":3}` |
| 授权人/理由 | operator，2026-11-03 13:31；**本 override 只覆盖 DRW-0005 rev3** |
| 注册事件 | `drawing.validated` seq **112**（`DRW-0005/rev3/df168b59…`）；这是注册事实，不是 override |
| 其它事件 | **无**；M2 `milestone.closed` seq108 未改；无第二条 override、无 note/grant |

复检：`py -m codist.drawing check drawings/DRW-0005.md --stage full --require-checks --json` → **`[]` / exit 0**；同命令再跑 → `[]`，事件总数保持 **112**（幂等）。

### 3.3 codex 5d P1：EP-05 是既有入口换属主（未闭合）

codex 指出：EP-05 的 `invoke` 与 `DRW-0002` 已登记入口完全相同，把 `created_by` 记成 T03 仍是 `11-creator-relabeled` 的变体；且它实际跑 `prd_checks.check_consistency`，不是 REQ-62 的交付物追溯（后者在 `drawing_selfproof.check_deliverable_trace`，属 T02）。因此 `reviews/DRW-0005.rev3.md` §3 #5 的“入口真实性已关闭”**已撤回**。

rev3 已注册不能原地改写；修它需要 **DRW-0005 rev4 + 一条新的 `operator.override`**，超出本轮“rev3 + 一条 override”的授权。方案、待改文件、验收判据已写 `dispatch/M2/round-2026-11-03b-blocked.md`。

另两条 P2（rev4 一起修）：W-04/05/06 的 `--stage bogus` 负例只证明参数解析失败；`drawing_selfproof.py` 仍未进 DRW-0005 交付物清单。评审记录的 8 模块测试数已按实际更正为 **102 tests**。

## 4. R3：文档归零（已关闭）

- `docs/TODO.md`：DRW-0005 认领/步骤条目标 `[x]`（rev3 seq112）+ 注册后 P1/rev4 待授权；L1.5 四条欠账；M1 第 5 轮复跑摘要；顶部当前阶段改为 rev16 / 89 REQ / 108 AC，并注明旧条目是历史。
- `docs/M2-EXECUTABILITY-DESIGN.md` §8：L1.5 落地、DRW-0005 rev3 注册事实、P1/rev4 blocked。
- `docs/M2-DESIGN-REVIEW.md` §5：rev3 评审记录与“rev4 前必须复审”。
- `docs/HANDOFF_TWO_MACHINES.md`：`§1` 状态表与 `§1.1 M2 第 5 轮`；测试数 1123；HEAD 以 `git rev-parse` 为准。
- 未动 `reqdiscuss/codist/` 锚点标题，未重生成 `claims.json`；`claims check` 仍 0。

## 5. codex 轮次与处置

| 轮次 | 对象 | 结论 | 处置 |
|---|---|---|---|
| 5 | R1 | 不能收口：1 P1（多生产者互相跳过）+ 2 P2（null 字段、派生消费边界）+ 3 P3（注释） | P1 合并为“至少一个可用生产者”；P2 null 结构拒绝；P3 注释同步；派生消费边界登记欠账 |
| 5b | R1 修复 | P1 已修复；剩 1 P2（删除 `produces` 可让派生消费静默，欠账未登记） | 补回归用例 `test_deleting_producer_declaration_silences_derived_consumption`，设计 §3.8.5 + TODO 四条欠账写清 |
| 5c | R1 P2 登记 | **能收口**（P0/P1 无） | R1 提交 `22370a6` |
| 5d | R2 rev3 | **不能收口**：P1（EP-05 既有入口换属主）+ 2 P2 | P2 中测试数/TODO 已修；P1 需 rev4，写 blocked，R2 不以“已收口”提交 |

评审证据（仓库外）：`round5-prompt.md` / `round5-codex.md`、`round5b-*`、`round5c-*`、`round5d-*`（含 `.err`）。

## 6. 提交清单

| 提交 | 内容 |
|---|---|
| `22370a6` | `M2 R1: 产物闭包（REQ-71）落地，01/03 反例转红` |
| `c662c9d` | `M2 R2: DRW-0005 rev3 注册（override seq 111；codex P1 转 rev4 blocked）` |
| `260fdeb` | `M2 R3: 第 5 轮文档归零（R1 关闭、R2 rev3 注册 + P1/rev4 blocked）` |

本报告文件本身另有一个报告提交，不在上表；以 `git log` 为准。

## 7. 可复核收据（命令 + 当次关键输出）

| 命令 | 结果 |
|---|---|
| `py -m unittest discover -s tests -t .` | `Ran 1123 tests / OK`（R1 最终、R2 注册前后、R3 后各一次；最后一次 `91.515s`） |
| `py -m codist.ledger verify --full` | exit 0；账本 112 条，链完整 |
| `py -m codist.plan --check` | `docs\PROGRESS.md 与派生结果一致`，exit 0 |
| `py -m codist.claims check` | exit 0（275 锚点 / 1107 条款未变） |
| `py -m codist.sources check --prd prd/PRD-0001.md` | `codist：全部章节都有判定`，exit 0 |
| 9 张图 `py -m codist.drawing check drawings\DRW-000X.md --stage list` | DRW-0001/0002/0003/0004/0005/0007/0008/0009/0010 全 pass |
| `py -m codist.drawing check drawings/DRW-0005.md --stage full --require-checks --json` | `[]`，exit 0；复跑 `[]`，事件数不变 |
| `py -m codist.closure check --milestone M1 --json` | exit 0；`ok=true`、`gaps=[]`、`self_skipped=[]`；`digest=c3126a3b713a8fe81710f8139940018d5f62d897a18b4ab323a6c9a9e11b6db0`；`content_digest=918fd81f…`；`event_digest_matches=false` |
| `py -m codist.prd check prd/PRD-0001.md` / `milestones check` / `doctor` / `portability check --all` | 全部 exit 0（portability：清理 0、冻结 69） |
| R1 01/03 全阶段 CLI | 01 `['E_CONSUME_OUTSIDE_DEPENDENCY']`；03 `['E_ARTIFACT_UNUSED']`；均 exit 2 |

**历史漂移（不重写）**：M1 seq75 `evidence_digest` 原 `ea5c7ec5…`，本轮复跑 `c3126a3b…`（R1 新增测试导致）；M2 seq108 的 `event_digest` 也因本轮 rev3 注册而不再匹配。两者都是历史事实，未改写账本、未重收口。

## 8. 仍开 / 边界

1. **R2 P1（最高优先）**：DRW-0005 rev4 + 新的一条 `operator.override`，修 EP-05 的入口创建者语义/REQ-62 能力归属；待 operator 授权，见 blocked。
2. **R2 P2**：W-04/05/06 负例换成针对目标规则的反例；`drawing_selfproof.py` 进 DRW-0005 交付物清单（rev4 一起做）。
3. **L1.5 四条欠账**：隐式 module id 与命令模块名不做 path_prefix 映射；重复生产歧义不判；`W_ORDER_DECLARED_ONLY` 只覆盖声明了产物字段的任务；删除 `produces` 声明会让派生消费静默（声明完整性边界，回归用例已锁）。
4. **其它既有欠账**：claims 条款级细判、旧图整仓 `discover` 证据、M1/M2 摘要历史漂移；均保留在 `docs/TODO.md`。
5. **未做**：没有 rev4、没有第二条 override、没有改其它图/里程碑、没有 push、没有重启/新建 DSH 服务。
