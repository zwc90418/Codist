# 第 11 轮报告（`fix-round-2026-11-04d`）：关 codex round10 的 P1-1（3/4）

> **结论先行**
>
> - **P1-1 关掉 3 条、残留 1 条**：`DRW-0002` EP-09/EP-10 → `ref{DRW-0001,25,EP-04}`、
>   `DRW-0003` EP-03 → `ref{DRW-0001,25,EP-02}`，各写 `ref.reason`；**`DRW-0002` EP-11
>   （`codist.milestones check`）没关**——83 个已登记 revision 里没有逐字同签名的孪生入口，
>   照字面引用 `EP-09` 会把最终 invoke 变成**写账本**的 `milestones confirm`（集成自检要原样
>   跑它）并打断 AC-30/AC-62。**要第 3 条 override（给 `DRW-0004` 补 `check` 入口）**，
>   见 `dispatch/M2/round-2026-11-04d-blocked.md`。**本轮不声称“P1-1 全关”。**
> - **先补了检查再改图**：新码 `E_ENTRY_RELABELED` 进 `8.16` 闭集（`run_checks` 与
>   `codist.drawing audit` 都跑，对照表只收“已注册且可信”的图）。真实收据：`DRW-0002` rev22、
>   `DRW-0003` rev14 在 audit 下各报 **1** 条，rev23/rev15 修完后各 **0**；`DRW-0001` 的 101 条
>   一字未变（红线）。
> - **契约**：`@5` 的 `ref` 允许引用**更早/同里程碑**已注册入口、**不要求** handover 边，
>   条件是非空 `ref.reason` **且能证明**目标（直接目标 + 最终入口）的里程碑不晚于本图；
>   纯消费（无 wiring、没有本地承载符号）可省略 `resolution_by`，但**填了仍按原口径判**；
>   `@4` 的 `reason` 仍是未定义字段。其余校验（目标图/版本已注册、入口存在、创建者从原图读、
>   整链复核、环/链长）一条没放。
> - **两图**：`DRW-0002` rev23（`7da7d75e…`，override 135 / validated 137）、`DRW-0003`
>   rev15（`a54df381…`，136 / 138）；两图 audit **0**、`--stage full --require-checks` `[]` 且幂等。
> - **重收口**：`closure check --milestone M2` → `ok:true`、`gaps:[]`、`event_digest_matches:true`
>   （`evidence_digest = 20bd7597…`，仍是 seq **134**）；`confirm` 返回 `appended:false`、
>   `idempotent:true`——`DRW-0003` rev15 没改任何 M2 step 命令，证据摘要与 seq 134 **逐字相同**，
>   append-only 语义不追加重复事件。旧 seq 108 与 seq 134 都保留为历史。
> - **账本 134 → 138**（2 override + 2 validated；授权的第 5 条“第 2 次重收口事件”**按工具语义不需要**，
>   没有硬写）。全量 **1268 tests OK**；六道门禁全 exit 0；9 张图 `--stage list` 全 `[]`。
> - **codex 三轮**：round11（P0=0 / P1=2 / P2=1）→ 修完后 round11b（P0=0 / **P1=1** / P2=1）→
>   再修完后 **round11c：P0=0 / P1=1（只剩 EP-11）/ P2=0**。P1=1 就是那条授权外的残留。

## 1. 改了什么

| 对象 | 改前 | 改后 | 收据 |
|---|---|---|---|
| `codist/drawing@5` 的 `ref` | 三键；必须与被引用图有依赖边；`resolution_by` 必填且覆盖 wiring.to 属主 | 新增**可选** `ref.reason`（非空）；有 reason 时允许更早/同里程碑、无依赖边，但必须**能证明**目标不晚于本图；纯消费引用可省略 `resolution_by`（填了不免检） | `drawing_schema.py`、`drawing_selfproof.check_references`、`drawing.load_milestone_ranks`；`docs/DRAWING-CODES.md` §8.16 |
| 新码 `E_ENTRY_RELABELED` | 不存在（audit 对这条 P1 是盲的） | 入口 `invoke` 与另一张已注册图里的入口**逐字同签名**、本图既没声明/接收该 CLI 模块、这条入口也没有本图 wiring → 必须 `ref` | 8.16 闭集 + fix；`drawing_codes.py`、`check_entrypoint_relabels`、`drawing.load_registered_entrypoints`、`run_checks`、`drawing_audit` |
| 测试 | — | `tests/test_entry_relabel.py` **22 条**：同签名+`created_by` 拒、`ref` 通过、三种豁免、`@4` 不判、无对照表不猜、跨里程碑（更早/同/更晚/不可证）、纯消费省略 vs 填了不免检、划分表严格性（重复/空 id/非法 after/未声明前置/环/并列/缺文件） | 全量 1246 → **1268** |
| 两处旧夹具适配 | — | ① `test_declaration_at2.reissue_at2` 在降到 `@2` 时删掉 `ref` 入口（`@2` 表达不了引用，语义层本来 `@3` 才跑）；② `test_owner_handover` 的“被让出的命令仍在 0002”只比对**创建形式**入口（`ref` 没有 `invoke`）。判定口径一字未改 | 两个测试各自仍断言原意图 |

## 2. 两图的 rev / override

| 图 | rev | override | validated | `drawing_hash` | audit 前后 | 关键处置 |
|---|---|---|---|---|---|---|
| `DRW-0002`（`@5`，M1） | rev22 → **rev23** | **135** | **137** | `7da7d75eae6f5db94ac4b0aec6fc295da589cb524acd3b8c8a9ebbcb79ead8f0` | **1 → 0** | EP-09/EP-10 → `ref{DRW-0001,25,EP-04}` + `ref.reason`（删 `created_by`/`invoke`）；`T01/C-01`、`T10/C-01` 的 `codist.plan --write` 改 `unittest tests.test_plan`（没有任何 AC 依赖 `--write`；`AC-42`/`AC-65` 都是 `--check`） |
| `DRW-0003`（`@5`，M2） | rev14 → **rev15** | **136** | **138** | `a54df381a10e44313f727a31cca4b343b3ed94762577045de283845914734ae1` | **1 → 0** | EP-03 → `ref{DRW-0001,25,EP-02}` + `ref.reason`；step/scope/wiring/traces 一字未动 |
| `DRW-0001`（`@2`，红线） | rev25 未动 | — | — | — | 101 → **101** | 文件字节与 HEAD 逐字节相同；新码对它的 9 个入口全部因“本图声明了该模块”豁免 |

两图 `check --stage list` `[]`、`--stage full --require-checks` `[]`、复跑 138 → 138（幂等）。评审记录：
`reviews/DRW-0002.rev23.md`、`reviews/DRW-0003.rev15.md`；干跑记录两段已追加（新编号缺口 44–49 / 34–35）。

## 3. 重收口与三条事件的关系

| 事件 | seq | `evidence_digest` | 关系 |
|---|---|---|---|
| M1 收口（历史） | 75 | `ea5c7ec5…` | 与 M2 无关，未动 |
| M2 第 1 次收口（历史） | 108 | `568d71b3…` | 保留为历史，未改写 |
| M2 第 2 次收口 | **134** | **`20bd7597…`** | 本轮复跑仍**逐字匹配**（`event_digest_matches:true`），因此**没有第 3 条事件** |

本轮 `confirm` 的 `appended:false` 不是“没做重收口”，而是工具的可证结论：M2 收口记录的是**证据**
（77 条任务命令 / 24 条 AC 命令的 cmd、expect_exit、actual_exit、output 摘要），`DRW-0003` rev15
改的是入口形式，一条 step 命令都没动 → 摘要不变 → 同一证据重复收口按 append-only 语义不追加。
`content_digest` 本轮为 `f64481e6…`（含测试套件有效数字，本来就随套件增长，不参与历史比对）。

## 4. codex（只读；日志在 `dispatch/M2/round11*-codex.md`，机器路径已去机器化）

### 4.1 round11（首评）

| 项 | 结论 / 处置 |
|---|---|
| 结论 | **P0=0、P1=2、P2=1**；明确回答 **P1-1 部分关闭（3/4）**，EP-11 算 P1 残留 |
| P1-① | `DRW-0002` EP-11 仍以本图 T05 声明既有 `milestones check` 的创建者 → **授权外，不修**，见 blocked |
| P1-② | `ref.reason` 的放宽没有限制为“更早/同里程碑”，可引用**更晚**里程碑的入口 → **已修**：`load_milestone_ranks`（`after` 闭包 + 严格读取）+ `_milestone_order_problem`（直接目标与最终入口两处都判，不可证即拒） |
| P2 | 纯消费引用把**已填写的**非法 `resolution_by` 也一起跳过 → **已修**：只有 `None`/`[]` 才跳过，填了仍按 `E_ENTRY_REF_CONFLICT`/`E_ENTRY_REF_RESOLUTION` 判 |

### 4.2 round11b（复评）

| 项 | 结论 / 处置 |
|---|---|
| 结论 | **P0=0、P1=1（只剩 EP-11）、P2=1** |
| P2 | `load_milestone_ranks` 没有拒绝**重复里程碑 id**/非法 `after`，重复 id 会让两条里程碑拿到相同序号（尚未证明能绕过注册门禁，故计 P2）→ **已修**：读取器严格化（重复/空 id、非数组或非字符串 `after`、未声明前置、成环、**并列**都返回空表；序号 = 祖先个数，全序下必互异） |

### 4.3 round11c（三评）

| 项 | 结论 / 处置 |
|---|---|
| 结论 | **P0=0、P1=1（只剩 EP-11）、P2=0**；明确“上一轮 P2 可关闭”“audit 为 0 不代表 EP-11 那条人工判定关闭” |
| 复核 | 内存穷举 512 种三节点关系 + 2,000 节点逆序长链未发现序号碰撞；`DRW-0001` 与 HEAD 逐字节相同；`DRW-0002/0003` audit 0 |
| P3 | 空字符串里程碑 id 未被拒 → **已修**（`id.strip()` 非空），加两条反例 |
| 限制 | 只读沙箱里 22 条中 20 条通过（2 条要写临时目录）、`closure`/全量测试没跑 → 上述全量与收口数字来自我方本地实跑（§7） |

## 5. 提交清单（从旧到新）

| 提交 | 内容 |
|---|---|
| `541b4e7` | **工具**：`@5` `ref.reason` + 更早/同里程碑判据 + 纯消费口径 + `E_ENTRY_RELABELED` + `load_registered_entrypoints`/`load_milestone_ranks` + 8.16 文档 + `tests/test_entry_relabel.py` + 两处旧夹具适配 |
| `b0f1d38` | **`M2 DRW-0002 rev23 / DRW-0003 rev15`**：两图机器块与产物、`REGISTRY.json`、账本 135–138、两段干跑记录、两份评审记录（账本是 append-only 单文件，四条事件在同一提交；**注册顺序仍是先 0002 后 0003**） |
| `60e1478` | **`M2 重收口 2 复核`**：无新账本事件（证据摘要未变），内容为 TODO / 设计 §8·§11 / 评审 §5 / HANDOFF / `PROGRESS` |
| 本轮报告提交 | 本报告、blocked、三轮 codex 提示与输出（提交号以 `git log` 为准） |

（本轮只动上表文件，未 push、未重启 DSH。）

## 6. 仍未关闭 / 欠账

| 项 | owner | 到期 |
|---|---|---|
| **`DRW-0002` EP-11（`codist.milestones check`）**：P1-1 残留；要第 3 条 override（`DRW-0004` rev4 补 `check` 入口）才能关 | operator | 下一次维护轮开工前 |
| `E_ENTRY_RELABELED` 只覆盖“逐字同签名”，不覆盖“同 CLI 不同子命令”：扩到 CLI 家族级要先解决 EP-11 的引用目标 | operator | 与上条同批 |
| `DRW-0002` T11 的 `declarations.created[0].reason` 仍写“REQ-73 的收据”（历史文字） | DRW-0002 下次升版 | 下次碰 T11 |
| M1 的 `event_digest_matches` 仍为 `false`（重收口 M1 需新 `milestone.closed`，不在本轮预算） | operator | M2 之后第一个维护轮 |
| `ARCH-0001` 机器块只覆盖 rev2 的 42 模块；`check_registration` 的候选稿时序；REQ-74 三条实现缺口；`--help` 弱证据 | supervisor / DRW-0004 | 见 `docs/TODO.md` |

## 7. 验收判据对照

| 判据 | 结果 |
|---|---|
| ① `DRW-0002` rev23 / `DRW-0003` rev15：audit 0、full `[]` 且幂等 | 成立（0 / `[]` / 138 → 138） |
| ② `closure check --milestone M2`：`event_digest_matches:true`、`gaps:[]`、`ok:true` | 成立（seq 134，`20bd7597…`） |
| ③ `ledger verify --full` / `plan --check` / `claims check` / `sources check --prd` / `portability check --all` | 全 exit 0 |
| ④ 全量测试 | **1268 tests OK**（起点 1246，+22） |
| ⑤ 账本只新增 5 条（134 → 139 左右）；override 只 2 条 | **134 → 138**（2 override + 2 validated）；**少 1 条**是“第 2 次重收口事件”按工具语义不需要（§3） |
| ⑥ codex 明确回答 P1-1 已关闭、无未处置 P0/P1 | **不成立**：round11c 判 P0=0 / P1=1（EP-11 残留）/ P2=0，已单列 blocked（§4.3） |
