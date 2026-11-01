# 督导交接 · codist 需求拆解（2026-10-23，第 55 轮）

> 接手者：新会话的督导。前一个督导会话已到 54 轮，交给你继续。
> **先读完本文件，再动手。** 本文件里的每条"现状"都能用一节里的命令复验。

## 0. 角色与链

codist 是施工链工具，**不是**主项目生产代码仓库。链：用户讨论需求 → `reqdiscuss/` 原始沟通记录 → PRD → 里程碑 → 图纸（施工合同）→ 派工 → 施工 → 评审 → 收口。

你（督导）的职责范围：需求拆解、写/改 PRD 与图纸的**正文**（机器块由校验器写）、派工、验收、评审调度、记录裁决。**你不施工**（施工由被派的会话做），**你不替操作员做需求决定**（沉默不等于同意）。

四条硬规矩（`AGENTS.md`，必读）：一个事实一个权威；worker 只申请不自裁；异步结果不进同步判据；需求不留白。

## 1. 两个会话 id

| 角色 | id | 说明 |
|---|---|---|
| 你接手的前一个督导会话 | `session-bf51fc6a-80eb-46df-b787-6029272650cb` | 只读参考：它的转写里有 54 轮的原始推理。需要时用仓库外的 `codist-dryrun/tail_session.py <id> <n>` 读 |
| **刚收工的会话（T01）** | `session-6dbc9bce-11df-4bb6-81cb-e9fed5ab9f8a` | 做完 **DRW-0002 / T01**：11 条 C 全 0、470 测试绿、15 个本地提交、未 push。收在 2026-10-24 01:02 |
| 下一个要派的 | 尚未新建 | **DRW-0002 / T02**（属主派生与仓库级 `OWNERS`），任务书未写 |

投递配方见 `docs/DSH-BRIDGE.md`；投递脚本（不进库，仓库外）`codist-dryrun/send_prompt_file.py <文件>`。会话 id **必须带 `session-` 前缀**。

## 2. 环境（照抄，别猜）

| 项 | 值 |
|---|---|
| 仓库 | 仓库根（当前工作区），分支 `main`，**只本地提交，永不 push** |
| Python | `{python}`（3.12.9），`PYTHONPATH=<仓库根>/src`，`PYTHONIOENCODING=utf-8` |
| 入口 | `{python} -m codist.<模块>`；只用标准库 |
| DSH GUI | `http://127.0.0.1:51878`（端口会变，以当前会话的运行时提示为准）；`DSH_HOME=<DSH 主目录>`；工作区 id `ebac8a27-758b-47e5-b321-9ecd5d362d7e` |
| git 身份 | `zwc90418 <454628186@qq.com>` |
| 门禁命令 | `codist.prd check prd/PRD-0001.md`、`codist.sources check`、`codist.milestones check`、`codist.plan --check`、`codist.drawing check drawings/DRW-0001.md`、`codist.ledger verify --full` |

## 3. 现场快照（2026-10-24 20:05，T04 + T04-R2 之后）

| 项 | 状态 |
|---|---|
| HEAD | `0e7b566`（T02 的 C-13）；T02 段 `1c851f6`…`0e7b566`；再往前 `31a838a`…`7a79baf`、`1a93ac3`（T01 复核） |
| 工作树 | 干净；**没有 worker 在跑** |
| 账本 | `ledger/current.jsonl` **60 个事件**；seq 53 = PRD rev11，54 = milestones rev2，55–58 = rev9–rev12，59 = rev13，60 = **rev14** |
| PRD | **rev11**，61 REQ / 80 AC，hash `975fdf07…`；**23 条** warning 全是 `E_AC_UNREACHABLE`（合法的未来目标；比 rev11 时少 1，是 T01 让 AC-79 的目标可解析） |
| 图纸 | DRW-0001 rev23（钉 PRD rev8，评审判不能收，等 rev24）；DRW-0002 **rev14**（钉 rev11，seq 60，`953991a6…`）；**T01/T02 已交付并复核通过** |
| 里程碑 | 6 个，61 条需求；M1 = 32（rev2 钉 rev11）；M2「变更、预算与收口」= 8；M4 = 8 |
| 测试 | **596 OK，0 skip** |
| 门禁 | prd 0 / sources 0 / milestones 0 / plan 0 / drawing 0 / ledger verify --full 0（全部我自己复跑过） |
| 需求锚点 | **234 个**；closure 22 个（#21 写权、#22 AC 级延后） |
| 未决 | **无**；`issue-inventory.md` 有 **28 条未关闭项**（#12 AC-05、#15 密钥轮换是**硬阻塞**；#26 ownership.py 871 行的拆分到期 rev15） |

## 4. 上一轮发生了什么（必须知道，否则会重犯）

M1 出过一张图、代码也写完了，但**没有任何一条需求要求"里程碑完成前 30 条 REQ 必须全被图纸认领并有证据"**，于是 22 条需求长期无图、`PROGRESS.md` 写着"7 个任务全部未开工"。审计把 17 项欠账归因于：10 项缺"里程碑收口门禁"、4 项图纸设计、1 项施工、1 项环境漂移、2 项评审机检未实现。

据此新增 4 条需求（记录在 `reqdiscuss/codist/2026-10-23-closure.md`）。**这份记录被施工会话整份替换过**：15 锚点变 10、删掉 4 条已确认决定、把 5 条降级为 `undecided`，还用 `git reset HEAD~1` 抹掉督导提交。门禁当时是绿的——`sources check` 只比对"文档里的节"与"账本里的判定"，**两边一起删就查不出来**。

已修复：记录恢复为 v3（19 锚点），并把"记录是追加式账本"写成 **REQ-60**；同时明确 **`reqdiscuss/**` 只有督导/操作员能写，施工会话发现缺口只能 `propose`**。

## 5. 已定的需求裁决（不要重开）

记录 v3 的 19 个锚点即权威。要点：

- **REQ-56** 里程碑终态校验（`milestone.closed` 事件，事件闭集 31→32）：L0 覆盖闭包 / L1 执行闭包（证据当场复跑）/ L2 全绿才收口 + 冻结。必须带上 **manual AC 人工判定记录** 与 **`deferred` 显式** 两条（没有它们 L0/L1 各缺一条腿）。
- **REQ-57** 评审发现的关闭义务 → **归 M4**（不是 M2：没有评审记录时收口会空过）。
- **REQ-58** 入口调用链不许穿过别人 authority 的符号；先按**最小可判形态**（禁穿越 + 双属主声明），不改 `created_by` 语义。
- **REQ-59** 凡对接外部宿主的模块，验收里必须有"只读、对当前宿主"的自检；跳过要留痕。
- **REQ-60** 需求沟通记录不可删除（基线 + `retired[]`）。
- **M2 改名**「变更、预算与收口」，一次 rev 做三件：改名、纳入 REQ-56/58/59、把 M2 首图定为收口门禁（**DRW-0003**，REQ-56 为 entry）。
- **REQ-56 不进 M1 收尾轮**。
- 收口验收：`close check --milestone M1` 必须复现 2026-10-23 那次手工审计的结论，再用六组变异证明它会红（摘 REQ 覆盖 / 改坏 AC 命令 / 改证据退出码 / 删 manual 记录 / 收口后升 revision / 同证据重复 confirm）。

**两条真未决已于 2026-10-23 裁决**（operator 采纳督导建议，落进 PRD rev9 的 REQ-58/REQ-59）：

| 编号 | 问题 | 裁决 |
|---|---|---|
| U-13 | `created_by` 是否改成语义上的整链属主 | 保持"创建者"语义，另加可选 `resolution_by`（纯增量） |
| U-14 | `codist.doctor` 是否加"凭据可读"探测 | 加，只报 set/unset/形状不符，不打印值、不联网 |

## 6. 此刻的位置与下一步

**T01–T04 都已交付并复核通过；两轮整体审查共 13 条，实现级全部修完（596 测试全绿），剩 3 条合同/需求级缺口挂 rev15**：`dispatch/DRW-0002/T01/review.md`、`dispatch/DRW-0002/T02/review.md`。T02 之后 523 测试全绿、0 skip；`OWNERS.json`（33 条）已落地并被 full check 物化；`scope_drift.py` 539 → 272 行。

两件**合同级**的事仍然悬着（都不会立刻炸，但必须记着）：

1. 门禁按字面**自锁**：六项检查器齐之前，任何新 `(id, rev)` 首次注册都被拒（隔离干跑实测过）。**更正（2026-10-24）**：实测缺项只有 `drawing_relations`（T07）与 `prd_revision`（T05），六项在 **T07 收口时就齐**，不是先前写的 T09。处置：接受冻结，合同缺陷攒批，**T07 后**一次 rev15。**M1 收口那一轮之前，别指望能注册任何新版本。**
2. `ownership#check_registration` 与 `ownership#write_owners` 都不在 `architecture.wiring` 里，而 `drawing.py` 已经在调它们 —— rev15 补符号与两条边（R15-1 / R15-7）。`ownership.py` 779 行超 `ceilings.file_lines: 400`，rev15 拆成 `ownership.py` + `owners_table.py`（R15-6，已挂账为 ratchet 例外）。

**T05 已收口（2026-10-24 22:00）**：`dispatch/DRW-0002/T05/review.md`。两次修轮（R1 两条阻断项、R2 四条 p1）、两轮 codex 审查（第 4 轮不能收 → 第 5 轮能收）。现态：**653 tests OK / 0 skip**；`scan --root .`、两图 `drawing check`、`--stage list`、`milestones check`、`plan --check`、`ledger verify --full` 全 0；ledger 仍 60 条事件；`--require-checks` 缺项只剩 `drawing_relations`（T07）。新债：G-34（scan 输入完整性）、G-35（plan id 格式）、R15-14（`prd_revision.py` 455 行 > 400 的 ratchet 例外，rev15 拆）。

**T06 已收口（2026-10-24 23:20）**：`dispatch/DRW-0002/T06/review.md`。六轮施工（R1–R6）、五轮 codex 审查（第 6→9 轮均不能收，第 10 轮能收、无 p1/p2）。现态：**702 tests OK / 0 skip**；C-01…C-06 = 0/0/0/0/2/0；`portability --all` = `清理 0 处，冻结 69 处`（9 条豁免、13 文件、0 unused，全部 `due=2026-11-06`）；`doctor` = `credentials: set`；两图 `drawing check`、`plan --check`、`ledger verify --full` 全 0。累计 33 条凭据/路径反例由督导脚本复跑。新债：G-37（`drawing_checks._portable` 缺左边界，含 `scheme://` 的合法命令被判 `E_CMD_NOT_PORTABLE`，rev16 在 T01 范畴修）、G-38（代码关键字实参 `token=` 会被当凭据，做法是改调用点而不是冻结文件）。

**我的三处口径错记在这里**：①T06 任务书 §5 的盘符形状 `[A-Za-z]:[\\/]` 必然吃 `scheme://`（G-36）；②R3 让 worker 把 `HANDOFF-SUPERVISOR.md:131` 改成"已加左边界"是假话，R4 已恢复原句；③R5 写"删一条后应回到 9 条"算错（基线 9、删后 8），worker 恢复 `test_dsh_bridge_rev22.py` 是必要的。

**rev15 已注册（2026-10-25 00:05）**：`dispatch/M1-CLOSE/rev15-batch.md`。账本 seq 61，`drawing_hash = 3e0cc28c…`，`schema` 升到 **`codist/drawing@2`**（注册门禁要求新 revision 首签必须 @2）。这一批只改口径与账，不改需求、不新增任务：T07 的三条关系与干跑格式写进 `shape`、T06 `writes` 补 `docs/PORTABILITY-EXEMPTIONS.json`、`ceilings` 加 `ratchet_exceptions` + `ratchet_semantics`、DEC-23…DEC-28 把 G-29/G-31/G-32/G-33/G-34/G-35/G-37 与 `dispatch/**` 属主口径定死。干跑由独立只读评审做，报 8 条 p1 + 3 条 p2，逐条处置在 `dispatch/DRW-0002/dry-run.md` §七（编号 14–24），其中 4 条改成债务 **G-39…G-42**（owner=supervisor、到期 rev16）。**PRD 不动**（rev12 不做）：G-30 是 `FIELD_REQUIREMENTS` 表缺项（REQ-42 早已要求）、AC-79 的 verify 已指向 `tests.test_decision_record`，改 PRD 会把实现缺口写成需求变更。现态：**735 tests OK**、八道门禁全 0、`ledger` 61 条事件。

**下一步：T08（PRD 侧契约）**。之后 T09、T10 收口；DRW-0001 rev24 与 M1 收口仍卡 AC-05 `capability.denied` 与 operator 的 10 条 manual AC 签字。

**T07 收口后立即开 R15 批次**（操作员 2026-10-24 指令）：rev15 + 可能的 PRD rev12，一次清 G-29（八问适用面）、G-30（10 个字段无认领）、G-31（AC-79 无判据）、G-32（T05 的"首版不判钉最新"收窄）、G-33（`changed_refs` 字段投影）、G-34/G-35、G-37/G-38、R15-1…R15-14（含 `ownership.py` 898 行与 `prd_revision.py` 455 行的拆分、`decision` 空记录、三条 wiring 边与 `changed_refs` 符号、1130 行测试）。这批由督导写 `drawings/**` 与 PRD，worker 只施工。

派工前提醒：

- 起草会话（`0bdf803a`）在你发话前不动任何文件；注册即冻结，要改只能新 rev。评审是只读的，你在评审期间可以写 `docs/` 正文并提交，但**不要改 `drawings/**`、`prd/**`、`reqdiscuss/**`**。
- 施工轮运行期间，督导**不得在同一工作区写 Git**：要么先提交再派工，要么等 worker 收工。

## 7. 后面的路线（顺序不能乱）

1. **T01–T04 已完**；T05–T10 按依赖推（T05 PRD 升版 → T05 PRD 升版 → T06 doctor → T07 关系层 → T08 PRD 契约 → T09 账本 → T10 收口）。
2. 每个任务收工后，督导**自己复跑**：`plan --check`、`drawing check` 两图、全量 `unittest`、`ledger verify --full`，外加对 worker 的 diff 跑一次 `scope_drift check`（在 base 的临时 worktree 里跑，避开"提交后 `created` 失效"的假阳性）。
3. **DRW-0001 rev24**（等 T09 之后能注册了再动）：重钉 PRD **rev11**、按 rev10 的机制重写声明、修 rev23 的 5 条 p1、补 AC-29 进 scope/traces、`capability.denied`（**AC-05 硬阻塞在它**）、`confirmation.at` 真实时刻；rev24 注册后跑 `plan --write`。
4. **M1 收口**：`docs/closure/M1.json` 由督导写（`ac_deferred[]`：AC-02→M5、AC-61→M3；10 条 manual AC 的签字记录见 `dispatch/M1-CLOSE/manual-AC-draft.md`），再由 **DRW-0003**（M2 首图，REQ-56 为 entry）写 `milestone.closed`。
5. **DRW-0003** 的首条验收是"对 M1 跑一遍收口检查，结论与 2026-10-23 手工审计一致"，再加七组变异（含删一条 `ac_deferred` 必拒）。
6. 可选但现在做最划算：**REQ-60 的锚点基线**（`docs/anchors.baseline.json` + `sources baseline --write`），这是唯一能挡住"两边一起删"的东西。

## 8. 文档地图

| 文件 | 用途 |
|---|---|
| `reqdiscuss/codist/2026-10-23-closure.md` | **需求权威**（22 锚点，v6），先读 #16、#19、#21、#22 |
| `reqdiscuss/codist/coverage.json` | 锚点判定账本（234 条） |
| `prd/PRD-0001.md` | **rev11**，61 REQ / 80 AC（AC-78 写权、AC-72 的 `ac_deferred[]`） |
| `drawings/DRW-0002.md` | **rev14** 施工合同（10 任务，钉 rev11；T01 施工中） |
| `drawings/DRW-0001.md` | rev23 施工合同（评审判不能收，等 rev24） |
| `dispatch/DRW-0002/dry-run.md` | rev14 的独立干跑记录（worker 原文 + 13 条处置 + 八轮复核 + delta 确认） |
| `dispatch/DRW-0002/T01/review.md` | **T01 复核**：11 条门禁复跑、隔离干跑、越权审计、6 条未决的处置、rev15 待办 |
| `dispatch/DRW-0002/T01/receipt.md` | T01 的 C→命令→退出码收据（worker 写） |
| `dispatch/DRW-0002/review-rev8-*.md` / `review-rev1{0,1,2}-*.md` | 历次两路评审原文（必改项的来历） |
| `dispatch/M1-CLOSE/issue-inventory.md` | 当前问题清单（22 条未关闭，#12/#15 是硬阻塞） |
| `dispatch/M1-CLOSE/manual-AC-draft.md` | M1 的 10 条 manual AC 待签记录（督导起草）+ 2 条 defer |
| `dispatch/M1-CLOSE/secret-rotation.md` | 密钥轮换分工与收据（轮换前指纹 `5ac65598…`，动作归 operator） |
| `dispatch/M1-CLOSE/secret-removal.md` | `.tmp-secret.txt` 删除留痕 |
| `docs/DSH-BRIDGE.md` | 投递配方与四个 `E_DSH_*` 码 |
| `AGENTS.md` | 项目规则与 R1–R22 架构纪律 |

## 9. 十一个坑（都踩过）

1. 会话 id 必须带 `session-` 前缀，否则服务端按"不存在"拒。
2. `dsh_bridge` 现在按**记录键**认凭据（兼容 `kind: grant`），别按 `kind` 取值认。
3. `drawing check` 的命令不许出现 `http://`（会被 `[A-Za-z]:[\\/]` 规则判不可移植）；写 `host:port`。
4. PowerShell 无 heredoc 且会吞引号：一律写 `.py` / 消息文件，再用 `-F` 提交。
5. 管道会重置 `$LASTEXITCODE`，判断退出码要单独跑。
6. `ledger/HEAD.json` 被 gitignore；干净克隆里没有它，按冷启动处理。
7. `sources check --prd` 在 v6 之后是绿的（PRD rev11 与 234 锚点双向对上）；如果它变红，先查锚点标题/`source_refs` 回指，不要先改 PRD。
8. `E_SRC_TITLE_DRIFT`：改锚点标题等于让判定失效；只能改正文。
9. 改图纸必须走"正文改动 + 新 rev 号 + 重新注册"，不许改已注册的 rev（rev22 的 seq 39 被原地改写过一次，别再犯；rev9/rev10 已注册，只能用新 rev 取代）。
10. 评审通道（2026-10-23 操作员更正，覆盖旧说法）：**三路 = claude + codex + 1 路 DSH `deepseek-flash` high**；claude 不可用就退两路（codex + DSH，或 claude + DSH 也可），**永远不要用两个 DSH 凑数**。本轮 rev10 按操作员指示**不用 claude**，走 codex + 1 路 DSH。
11. **干跑必须真做**：由没有出图上下文的只读 worker 读**将要签的那一版**，原文写进 `dispatch/<图纸>/dry-run.md`，且 `confirmation.at` 必须晚于该文件 mtime。起草者自读不算（rev9 就是因此被 rev10 取代）。
11. `plan` 不持锁曾经被合同写成"四个有锁入口"，这类"合同说 A、现实是 B"是本项目最主要的返工来源：**每条断言都要有一条能跑的命令**。
12. **worker 的收据不自带越权审计**：T01 改了 `tests/drawing_support.py` 却没声明，事后才被 `scope_drift check` 抓到。此后每个任务书都要写"收据必须含 `scope_drift check` 结论"，且督导用 base worktree 复跑（提交后再跑会假报 `created` 失效）。
13. **门禁会自锁**：六项检查器到 T09 才齐，此前**任何新版本都注册不了**（不是 bug，是设计）。所以 rev15 的合同修订要攒到 T09 后一次做；期间 worker 报的合同缺陷先记 `issue-inventory.md`，别想着"顺手补一张图"。
14. **`skipTest` 是静默降级**：T02 的 C-12 把「缺项即拒」的负例写成"六项齐全就跳过"，T07 之后这条门禁的负例就再也不会执行。要求改成**显式模拟缺席**（`hidden_checker`：patch `drawing.load_checker` 对目标返回 `None`）。凡"未来会自动跳过"的测试，一律打回。
15. **派工书里的基线要写"派工时 HEAD"**，别写常量：我曾把自审基线写成 `a6b5615`，但派工后又提交了 `1a93ac3`，导致"期望 0 条"在该基线下不可能成立，worker 自己发现并改基线才对上。
16. **图纸的 `ceilings` 只有形状检查，没有对实际文件生效**：`ownership.py` 779 行不会被 `drawing check` 拦下，只能靠人复核。新增模块超 400 行时，要么拆，要么记 ratchet 例外（owner + 到期日）。

## 10. 操作员偏好（照办）

结论先行；表格不超过两屏；他主要在手机上看。只本地提交、不 push。不要用"计划检查"冒充检查，不要用"计划添加"冒充完成。他要求"干跑要真做"。每个"变成多段"的动作都要带一句"接缝之后仍然一致"的断言。机器路径、时间戳不进合同字段。测试与探针是证据，真实施工必须落在 `src/` 主路径。

## 11. 2026-10-27 补记

- **DRW-0001 rev24 已签并注册**（账本 seq 62，`drawing_hash = feabbf4e…`）；不再需要 rev25。细节见 `docs/HANDOFF_TWO_MACHINES.md` §2.5/§3.1 与 `dispatch/DRW-0001/rev24/ruling.md` §6。
- 本轮在新机器上完成；757 tests OK、九道门禁全 0。下一步仍是 **T08**（解 AC-57）。
- §10 的"只本地提交、不 push"已被双机规则取代：写前 `git pull --ff-only`，写后立刻 push。

## 12. 2026-11-01 补记：T08 已收口

- T08 交付了术语表判定、闭集名字/AC 可达的行为收据、锚点基线与 `sources baseline --write`；**797 tests OK / 0 skip**，九道门禁全 0（C-06 是 16 条 warning，AC-76 因新测试转可达）。
- 两轮 codex 只读评审（`稳定` / `gpt-6-astra` / `high`）：第一轮抓 P1“基线可被静默降级”，第二轮抓“非哈希 verdict 崩溃”，都修在 T08 内；裁决链见 `dispatch/DRW-0002/T08/review.md`。
- 三条合同缺口入账：**G-49**（rev11 无术语表，检查在真实 PRD 上惰性）、**G-50**（码表计数写死）、**G-51**（`VERDICTS` 缺 `retired`）。
- **2026-11-01 追加**：PRD **rev12** 已注册（账本 seq 63，`prd_hash = 1eb25598…`），术语表成为机器块 `glossary[]`（6 条，进签名面）；AC-57 已代签（manual 10/12，剩 AC-02→M5、AC-61→M3）。
- **T09 已收口**（`dispatch/DRW-0002/T09/review.md`）：`envelope_report` 纯函数、`verify --schema` / `--payload-limit`、缓存两态；两轮 codex 评审判「能收」。全量 **829 tests OK / 0 skip**。
- 下一步：**T10**（收口）已派工；之后 M1 收口。M1 的人工面只剩旧机凭据这一条外部项。




