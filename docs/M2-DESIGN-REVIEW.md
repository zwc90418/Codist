# M2 设计评审：Claude（opus 5-5 / xhigh）、operator 与我的取舍

> 对象：`docs/M2-EXECUTABILITY-DESIGN.md`（v1 的 12 条 REQ 候选与三图拆分）。
> 评审一：Claude Code 2.1.177，`--model claude-opus-5-5 --effort xhigh`，只读；日志在仓库外的临时目录，不入库。结论：**认可方向**（"闭合引用、不闭合交付"为根因），9 处该改（C-1…C-9），5 处我不采纳（D-1…D-5）。
> 评审二：operator 2026-11-01 追加"制品评审"（O-1），并认可 D-1…D-4 的保留/折中。
> 设计已按本文落成 v2；PRD rev13 按 v2 §4 起草。

## 1. 采纳 Claude 的（C-1…C-9）

| # | Claude 的观点 | 我原来的设计 | 判断 |
|---|---|---|---|
| C-1 | 新规则不能回溯 `@2`，否则 DRW-0002 被判红、M1 收不了口；阶段 1 就发 `@3` | 阶段 1 不加 schema、但要改判据 | **采纳**。版本门比豁免名单干净 |
| C-2 | DRW-0003 不装严格门/自证，先做纯收口器（rev12、`@2`） | 把 REQ-64/65/69 放进 DRW-0003 | **采纳**。原设计自相矛盾：新规则一生效，M1 自己就过不了 |
| C-3 | 范围变更账（原打算单立一条 REQ）并进 REQ-35 | 单立一条 REQ | **采纳**。REQ-35 原文已要求"谁批、增删、去向" |
| C-4 | REQ-69 一条塞 6 个决定，违反原子性 | 一条 REQ 六个判定 | **采纳**。拆成多条 AC，各自有夹具 |
| C-5 | REQ-63 反向追溯对存量码用棘轮，只判新增 | 全量认领 80 个码 | **采纳**。否则 `infrastructure` 变橡皮图章 |
| C-6 | `created_by == authority 属主`与 REQ-58 冲突，改"属主或声明 `resolution_by`" | 直接等于属主 | **采纳**；推翻 `test_drawing_relations.py:106-110` 要等 M1 冻结后走交接 |
| C-7 | `task.accepted` 事实源从 P2 提到 P0 | 列为 P2 | **采纳**。否则冻结/闭包/收口无可读事实 |
| C-8 | 12 组反例入库成夹具与 AC | 只在设计文档引用 | **采纳**。没有可复跑夹具，效果无法验收 |
| C-9 | 判定输入只读 block + 已注册产物 + 显式基线，不读工作树 | 未写死 | **采纳**。否则"产物存在"会在施工后自动变绿 |

## 2. 我不同意 Claude 的（D-1…D-5）

| # | Claude 主张 | 我的理由 | 结论 |
|---|---|---|---|
| D-1 | 删掉 REQ-68 评估器，用反例夹具替代 | 评估器是 operator 明确要的验证手段（"跑一遍看机器校验与手工调整差多少"）；只读跑检查出报告，可确定性 | **保留**，收窄：不生成内容、不写库；输出机器通过率 + 待评审清单 |
| D-2 | 删掉 PRD `capabilities[]`，隐形需求在图纸登记 `infrastructure` | operator 原话是"PRD 层面漏掉的中间层隐形需求"；只在图纸登记等于把澄清推迟到出图后 | **部分采纳**：rev13 不升 prd `@3`；用交付物回指 + `infrastructure` 追溯；`capabilities[]` 等反例集跑完再评估 |
| D-3 | 删掉 scaffold/生成期强制，门挂注册口 | operator 要"生成 PRD、图纸这块全部实现"，生成器是 M2 交付物；Claude 说对的是**门的位置** | **保留生成器**；AC 改为"产物过注册门"；删掉"生成期跑 L1/L2"这个不可判说法 |
| D-4 | 不要显式 `produces/consumes`，全部从 declarations/authority/命令派生 | 命令解析脆（unittest 目标、路径实参、`-m` 模块）；显式声明可审计，漂移能被检查抓 | **折中**：默认派生；派生不出的（新事件类型/新错误码/非文件产物）显式登记并回指 REQ；不引入步骤级字段 |
| D-5 | 术语使用侧闭环降级 M3 | 机器可判、成本低 | **采纳 Claude**：降到 M3，不进 M2 关键路径 |

## 3. operator 追加（O-1）：制品评审

**原话要点（两段）**：① 评估器除了收窄，还要加一道 **agent review**；review 现在只针对代码施工，PRD/里程碑/图纸除了机器校验还要过一遍 review；这不是 M2 的功能，先记 TODO，实现时细化；评审放在机器校验**之后**，reviewer 能看到机器结果；实现前由督导自由充当 reviewer。② 2026-11-01 澄清：所谓"收据"就是**来自会话的授权**，授权方式与现行一致——**PRD 每版都要用户确认**，不能一次性授权督导随意调整；**里程碑与图纸可以一次性授权督导**，由督导按情况签收并注册；**不需要机器强制校验**。

**我的处理**：

- 写进设计 v2 §3.7：要加的只有"机器校验之后再过一次 agent review"这道工序；不加收据对象、不加 `--receipt`、不绑内容哈希、不做机器校验。
- 授权模型**不动**：PRD 逐版 operator 确认（`confirmation` 块）；里程碑/图纸按现有一次性委派，督导签收（图纸 `confirmation.by=supervisor` 带 `capability_ref`）。
- 新需求 **REQ-72**（制品评审）进 PRD rev13，挂 **M4**；M4 的 `to_state` 拟扩写。
- **立即生效的做法**（无工具）：注册前我跑机器校验 → 写 `reviews/<ARTIFACT>-rev<n>.md`（机器结果 + 逐条意见 + 结论 + 授权来源）→ PRD 另需 operator 当版确认。
- **一处由此改写**：子句 id（"一条 REQ 一个决定"）原计划 M2 机器化，但 prd 不升 `@3` 就没有子句 schema，所以 **rev13 不注册它**，其语义判断部分（该合/该拆、矛盾、架构不适）交给 REQ-72 的 PRD 评审侧重。这是把"机器判不了的"显式交给评审，不是砍需求。

## 4. 最终 M2 计划（v2）

| 图 | 版本 | 内容 |
|---|---|---|
| **DRW-0003** | `@2`（钉 rev12） | 纯收口器：REQ-56（AC-72）、`task.accepted` 最小事实、`docs/closure`/收据属主、`check_manual` 接线、落盘 plan 校验；末任务写 M1 `milestone.closed` |
| **DRW-0004** | `@3` | 自证与严判：REQ-58、59、62、64（注册侧）、65（出图侧）、69（六条）、70、71（产物闭包）、跨图引用面、12 组反例夹具 |
| **DRW-0005** | `@3` | 变更治理与追溯：REQ-34/35（含范围变更账）、36、38、39、63（棘轮）、66、67 生成器、68 评估器 |
| 暂缓 | — | 子句 id（随 prd `@3`）、术语使用侧闭环、`capabilities[]`、步骤级 `produces/consumes`、符号/配置类产物 |
| M4 | — | REQ-72 制品评审（评审通道与模型、分制品清单、结论归宿、驳回处置）；不新增机器强制校验 |

## 5. 定稿前还要做的事

1. ✅ 设计文档按本文修订（v2）。
2. ✅ 12 组反例已入库 `tests/fixtures/executability/`，每组标 `expected_codes`（2026-11-03）。
3. ✅ PRD rev13：登记 REQ-62…71（M2）与 REQ-72（M4）+ `glossary` 补五词（D-1）；不注册子句 id 与术语使用侧闭环；变更清单见 `docs/PRD-0001.rev13-delta.md`。
4. ✅ `plan.milestones.json` 重新 confirm 到 rev3（seq 66：新 REQ 归属 + M2/M4 起止状态 + prd rev13 哈希）。
5. ✅ 每次注册前出 `reviews/<ARTIFACT>-rev<n>.md`（机器结果 + 逐条意见 + 结论 + 授权来源）；PRD 另需 operator 当版确认。`reviews/DRW-0005.rev3.md`、`reviews/DRW-0005.rev4.md`、`reviews/DRW-0005.rev5.md` 均已出；rev5 的评审含 codex round7/7b/7c 的逐条处置与结论（P1 已关、无未处置 P1）。
6. ✅ `codist/drawing@4` 的引用既有入口（2026-11-03 第 7 轮）：入口 `ref{drawing_id,revision,entrypoint}` + `resolution_by` 数组，9 条 `E_ENTRY_REF_*` 码进 8.16，`@1–@3` 只读兼容、首次注册必须 `@4`。DRW-0005 rev5（seq 115/116，`drawing_hash=d05a0f83…`）用该形式重写 EP-02/EP-03/EP-04，EP-04 不再声称本图创建 `codist.drawing` CLI。仍开着的欠账：`DRW-0002` handover 的 `capability_ref` 语义错（owner=DRW-0002 下次升版，到期=下一个里程碑开工前）；引用链 cap 与“依赖边取最新已注册 md”的边界（owner=supervisor，到期=下一张链式引用/引用既有入口的图注册前），逐条见 `docs/TODO.md`。
7. ⏸ 第 8 轮（2026-11-03/04）的“M2 在 `@4` 下彻底收口”**没做完**，停在 operator 决定上（详见 `dispatch/M2/round-2026-11-04a-blocked.md`）：① `E_ENTRY_CROSS_AUTHORITY` 的可表达属主上限是 2（`created_by` + 单个字符串 `resolution_by`），`DRW-0007/0008/0010` 的入口有 5 / 4 / 2 个外部属主，没有不缩声明的合规路；`DRW-0003` 有一条改图语义的 `ref` 路（要 operator 点头）。codex round8 判定“把 `resolution_by` 扩成数组”是**放宽 REQ-58/AC-74 的属主上限**，需要需求授权 + 契约版本化。② `DRW-0002` rev22 被三道门连拒（scope 门 → `E_TRACE_EMPTY`/`E_TRACE_AC_UNCOVERED` → 首次注册新 revision 必须 `@4`），只能并入将来一次完整升版。已落地：`discover` 证据口径、`codist.drawing audit`（只读体检）、`DRW-0009` rev2（seq 117/118）、`DRW-0004` rev3（seq 119/120）。**没有写第 2 条 `milestone.closed`**，M2 `event_digest_matches` 仍为 `false`（seq108 `568d71b3…`）。
8. ✅ 第 9/10 轮（2026-11-04）：PRD rev17（REQ-90/AC-109）+ `codist/drawing@5`（有序多跳 `resolution_by`）落地；`DRW-0010/0008/0007` 升 `@5`；第 10 轮完成 `DRW-0008` rev4（closure L1 的 `T03/C-02` 退出 1 修掉：`arch/ARCH-0001.md` 机器块 + 真实路径）、`DRW-0003` rev14、`DRW-0002` rev22（operator B-1① 授权的唯一缩范围：REQ-73/AC-92 移交 M2/`DRW-0004`）。**M2 重收口完成**：`milestone.closed` seq 134（`20bd7597…`），`event_digest_matches=true`、`gaps=[]`；旧 seq108 保留为历史。codex round9 的三条 P1（discover 缺值、引用链加载接缝、@5 引用形式顺序）已修（`649d4e5`），round9b/round10 的另外两条工具 P1 已修（`34936b6`）。**仍开 1 条 operator 阻塞**：round10 P1-1（无 wiring 入口重复声明既有 CLI 的 `created_by`，4 个入口）见 `dispatch/M2/round-2026-11-04c-blocked.md`。其余欠账逐条见 `docs/TODO.md` 的“M2 收口收尾与第 9/10 轮遗留”段。

9. ✅ 第 11 轮（2026-11-04，关 codex round10 P1-1）：`codist/drawing@5` 的 `ref` 扩展——允许引用**更早/同里程碑**的已注册入口、**不要求**本图与被引用图之间存在 handover 边，条件是非空 `ref.reason`；有 wiring 的引用仍按老口径判 `resolution_by`，纯消费（无 wiring、没有本地承载符号）不要求 `resolution_by`（`@4` 的 `reason` 仍是未定义字段）。新增 `E_ENTRY_RELABELED`（8.16 闭集）：入口 `invoke` 与另一张已注册图的入口**逐字同签名**、本图既没声明/接收该 CLI 模块、这条入口也没有本图 wiring 时，必须写成 `ref`。落地：`DRW-0002` rev23（EP-09/EP-10 → `ref{DRW-0001,25,EP-04}`，`plan --write` 两条步骤改 `unittest tests.test_plan`；override 135 / validated 137，`7da7d75e…`）、`DRW-0003` rev15（EP-03 → `ref{DRW-0001,25,EP-02}`；override 136 / validated 138，`a54df381…`），两图 audit 各 1 → 0。**M2 第 2 次重收口复跑**：`ok:true`、`gaps:[]`、`event_digest_matches:true`；`confirm` 为 `idempotent:true`（rev15 没改任何 M2 step 命令，证据摘要与 seq 134 逐字相同，append-only 语义不追加重复事件）。**残留 1 条**：`DRW-0002` EP-11（`codist.milestones check`）没有逐字同签名的已注册孪生入口；改成引用 `EP-09` 会把最终 invoke 变成写账本的 `confirm`、并打断 AC-30/AC-62 的 `check` 步骤，唯一干净出路是给 `DRW-0004` 升一版补入口（第 3 条 override）→ `dispatch/M2/round-2026-11-04d-blocked.md`。

10. ✅ 第 12 轮（2026-11-04，`fix-round-2026-11-04e`，彻底收口 M2）：operator 2026-11-04T20:35 选 A，**round10 P1-1 的四个入口全关**。`DRW-0004` rev4 补 `EP-05 = {python} -m codist.milestones check`（`created_by:"T04"`、`e2e` 同串、无 wiring；顺带按门禁要求 `@4`→`@5`、重钉 PRD rev17，并给 T05 加只读步骤 C-11 跑它的 e2e；override 139 / validated 140，`3c63285b…`）；`DRW-0002` rev24 把 EP-11 改成 `ref{DRW-0004,4,EP-05}` + `ref.reason`（override 141 / validated 142，`641481f1…`），`audit` rev23 **1 → 0**。`AC-30`/`AC-62` 的 `verify.cmd`、`T05/C-08`、`T10/C-19` 与最终 `invoke` 逐字相同（`_covers` 未放宽），`milestones check` 只读（账本 142 → 142）。**M2 第 3 次收口**：任务证据 77 → 78，`evidence_digest` 变 `26f17654…`，`milestone.closed` seq **143**，`closure check` → `ok:true`、`gaps:[]`、`event_digest_matches:true`；旧 seq 108/134 保留为历史。codex round12 只读复核：P0=0 / P1=0。**仍开**：`E_ENTRY_RELABELED` 的“逐字签名 vs 同 CLI 家族”边界（owner=operator，到期=下一张要登记此类入口的 `@5` 图注册前）。

11. ✅ 第 13 轮（2026-11-04，`fix-round-2026-11-05a`，M1 也照 M2 的方式收口）：operator 2026-11-04T21:14 授权。`DRW-0001` rev26（override 144 / validated 145）把 `audit` **101 → 0**：46 个交付物补真实 `req_refs`（3 条基线类如实登记 `infrastructure`）、10 条 AC 补逐字步骤、9 条入口用本图内有序 `resolution_by`（EP-01/02/03 `["T02"]`、EP-04/08/09 `["T01"]`）、6 条 e2e 与 `invoke` 归一、6 条 wiring 由真跑步骤走到；rev27（override 146 / validated 147）再补 4 条“最小根上也逐字执行”的 AC 步骤。M1 重收口 `milestone.closed` seq **148**（`c0b1c0c4…`），`closure check` → `ok:true`、`gaps:[]`、`event_digest_matches:true`；M2 的 seq 143 与 `DRW-0002/0003` 未动（两图 `audit` 仍 0）。范围纠偏：REQ-06（属 M3）移出本图 `scope`，M1 的 32 条 REQ 未减。工具补 `drawings/archive/<id>.rev<rev>.md` 历史正文快照（可核验契约来源，不猜）。**仍开**：claims 条款级（REQ-76，owner=supervisor，M3 开工前）、`E_ENTRY_RELABELED` 的 CLI 家族边界（owner=operator）。

> 第 6 轮状态（2026-11-03，历史）：R1 已提交 `22370a6`（REQ-71 产物闭包）；R2 已提交 `c662c9d`（DRW-0005 rev3 注册，seq 111/112）；rev4 提交 `59c1038`（seq 113/114，`682704d1…`）。round6 的 P1（EP-04 `created_by` 声称创建既有 CLI）与 P2（文档/欠账未同步）在第 7 轮关闭：rev5 注册 seq 115/116（`d05a0f83…`），codex round7/7b/7c 结论见 `reviews/DRW-0005.rev5.md`。
