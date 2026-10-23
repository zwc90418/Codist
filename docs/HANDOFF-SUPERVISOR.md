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
| 你接手的前一个督导会话 | `session-bf51fc6a-80eb-46df-b787-6029272650cb` | 只读参考：它的转写里有 54 轮的原始推理。需要时用 `F:\codist-dryrun\tail_session.py <id> <n>` 读 |
| **正在施工的会话** | `session-5b2ce889-54b0-4cec-8065-659029d5093c` | 工作区 = `F:\codist`，正在做 **DRW-0001 rev23**。它停过一次等你裁三条 p1，裁定已于 13:19 投出，它在跑 |

投递配方见 `docs/DSH-BRIDGE.md`；投递脚本（不进库）`F:\codist-dryrun\send_prompt_file.py <文件>`。会话 id **必须带 `session-` 前缀**。

## 2. 环境（照抄，别猜）

| 项 | 值 |
|---|---|
| 仓库 | `F:\codist`，分支 `main`，**只本地提交，永不 push** |
| Python | `E:\python\python.exe`（3.12.9），`PYTHONPATH=F:\codist\src`，`PYTHONIOENCODING=utf-8` |
| 入口 | `{python} -m codist.<模块>`；只用标准库 |
| DSH GUI | `http://127.0.0.1:59583`；`DSH_HOME=F:\_df_agent_home\dsh`；工作区 id `ebac8a27-758b-47e5-b321-9ecd5d362d7e` |
| git 身份 | `zwc90418 <454628186@qq.com>` |
| 门禁命令 | `codist.prd check prd/PRD-0001.md`、`codist.sources check`、`codist.milestones check`、`codist.plan --check`、`codist.drawing check drawings/DRW-0001.md`、`codist.ledger verify --full` |

## 3. 现场快照（2026-10-23 13:26）

| 项 | 状态 |
|---|---|
| HEAD | `f519827`（`8525734` 记录 v2 → `ccafaa0` 记录 v3 → `f519827` 裁定投递） |
| 工作树 | 干净 |
| 账本 | `ledger/current.jsonl` **39 个事件**，seq 39 = `drawing.validated` DRW-0001 rev22。**没有 `task.*` 事件**（M1 的完成只存在于 git 与 `dispatch/`） |
| PRD | rev8，55 REQ / 71 AC，hash `38f4e15c…`，19 条 warning 全是 `E_AC_UNREACHABLE`（合法的未来目标） |
| 图纸 | DRW-0001 rev22（7 任务 / 49 步 / 11 模块 / 9 入口 / 24 接线），hash `e81209c1…`；DRW-0002 **还没画** |
| 里程碑 | 6 个，M1 = 30 条 REQ；M2 = REQ-34/35/36/38/39（尚未改名） |
| 测试 | 433 OK |
| 门禁 | prd 0 / sources 0 / milestones 0 / plan 0 / drawing 0 / ledger verify --full 0 |
| `sources check --prd` | **退 2，预期红 12 条**：10 条 `E_SRC_UNRESOLVED`（等 PRD rev9）+ 2 条 `E_SRC_UNDECIDED_DROPPED`（U-13/U-14 等进 `undecided[]`） |
| 需求锚点 | 231 个，其中 `2026-10-23-closure` 19 个（10 `to_prd` / 3 `out_of_scope` / 1 `merged` / 2 `undecided`） |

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

**两条真未决**（owner=operator，附督导建议，等操作员一句话）：

| 编号 | 问题 | 督导建议 |
|---|---|---|
| U-13 | `created_by` 是否改成语义上的整链属主 | 保持现状，另加可选 `resolution_by`（纯增量，不动存量语义） |
| U-14 | `codist.doctor` 是否加"凭据可读"探测 | 加，只报 set/unset/形状不符，不打印值、不联网 |

## 6. 正在发生的事（你接手后的第一件事）

施工会话 `5b2ce889` 正在按 `dispatch/M1-CLOSE/ruling-rev23.md` 做 **rev23**：

| 裁定 | 内容 |
|---|---|
| 自判 | 手写排除清单作废，改**派生分类**（契约作者提交：只触及 `drawings/**`、`REGISTRY.json`、`ledger/current.jsonl`、`PROGRESS.md`、`dispatch/**`；且 hash 重算一致；每 rev 至多一条；先于所有任务提交） |
| `plan` | 加锁，`LedgerBusy` 分支变活退 4 |
| `writes` | 收紧到非模块路径；`created` 只在 HEAD 里不存在时有效；`modified` 补"只许改机器块目标字段" |
| 附带 | `E_REVISION_REWRITTEN` 落地（重号注册即拒）；**seq 39 不许再动**；判据 1 改成"每条 C-xx 一条可复跑收据"；第一批提交只前滚 |

它要交回：rev23 两路评审原文（新会话，`deepseek-flash` high）、C→命令→退出码 表、四组反证。

**注意**：它跑着的时候**不要在 `F:\codist` 写 git**（会撞车）。要提交就等它停下来。读、跑门禁、写 `docs/` 正文（不提交）都可以。

## 7. 后面的路线（顺序不能乱）

1. rev23 转绿 → 会话停下等你 → 派 **DRW-0002「M1 契约收尾」**（9 任务，REQ-37 为 entry）。
2. REQ-37 落地后由**操作员**写 **PRD rev9**：REQ-56/58/59/60 + 事件 31→32 + AC-72…76；把 10 条 `to_prd` 翻成 `prd` 并补 `target`；把 U-13/U-14 写进 `undecided[]`。
3. 里程碑 rev：M2 改名 + 纳入 56/58/59 + REQ-57 归 M4，重新确认。
4. **DRW-0003**（M2 首图，REQ-56 为 entry）。
5. 可选但现在做最划算：**REQ-60 的锚点基线**（`anchors.baseline.json` + `sources check` 比对），这是唯一能挡住"两边一起删"的东西。

## 8. 文档地图

| 文件 | 用途 |
|---|---|
| `reqdiscuss/codist/2026-10-23-closure.md` | **需求权威**（19 锚点，v3），先读 #16 与 #19 |
| `reqdiscuss/codist/coverage.json` | 锚点判定账本（231 条） |
| `prd/PRD-0001.md` | rev8，55 REQ / 71 AC |
| `drawings/DRW-0001.md` | rev22 施工合同（rev23 正在改） |
| `docs/M1-CLOSE-BRIEF.md` | 上一轮的派工要求书（含 6 缺陷 D1–D6、11 条 M1 欠账、§8 的 55 REQ 对照表） |
| `dispatch/M1-CLOSE/ruling-rev23.md` | 你上一轮投出的三条裁定 |
| `dispatch/DRW-0001/r1-close.md` | 第一批实测（433 OK、五门禁、反向判） |
| `dispatch/DRW-0001/review-rev22/independent-{a,b,c,d}.md` | 两轮四路评审原文（c/d 对修订稿判"不能收"） |
| `docs/HANDOFF-REV21.md` | 上一版图纸交接（历史） |
| `docs/DSH-BRIDGE.md` | 投递配方与四个 `E_DSH_*` 码 |
| `AGENTS.md` | 项目规则与 R1–R22 架构纪律 |

## 9. 十一个坑（都踩过）

1. 会话 id 必须带 `session-` 前缀，否则服务端按"不存在"拒。
2. `dsh_bridge` 现在按**记录键**认凭据（兼容 `kind: grant`），别按 `kind` 取值认。
3. `drawing check` 的命令不许出现 `http://`（会被 `[A-Za-z]:[\\/]` 规则判不可移植）；写 `host:port`。
4. PowerShell 无 heredoc 且会吞引号：一律写 `.py` / 消息文件，再用 `-F` 提交。
5. 管道会重置 `$LASTEXITCODE`，判断退出码要单独跑。
6. `ledger/HEAD.json` 被 gitignore；干净克隆里没有它，按冷启动处理。
7. `sources check --prd` 现在是红的，**这是预期**（等 rev9），别当回归。
8. `E_SRC_TITLE_DRIFT`：改锚点标题等于让判定失效；只能改正文。
9. 改图纸必须走"正文改动 + 新 rev 号 + 重新注册"，不许改已注册的 rev（rev22 的 seq 39 被原地改写过一次，别再犯）。
10. 评审通道（2026-10-23 操作员更正，覆盖旧说法）：**三路 = claude + codex + 1 路 DSH `deepseek-flash` high**；claude 不可用就退两路（codex + DSH，或 claude + DSH 也可），**永远不要用两个 DSH 凑数**。claude CLI 已装、能出实质结论，证据是 `dispatch/DRW-0001/T01/review/claude.md`；codex 在只读沙箱建不了临时目录（213 条环境错误），缺席时按两路。
11. `plan` 不持锁曾经被合同写成"四个有锁入口"，这类"合同说 A、现实是 B"是本项目最主要的返工来源：**每条断言都要有一条能跑的命令**。

## 10. 操作员偏好（照办）

结论先行；表格不超过两屏；他主要在手机上看。只本地提交、不 push。不要用"计划检查"冒充检查，不要用"计划添加"冒充完成。他要求"干跑要真做"。每个"变成多段"的动作都要带一句"接缝之后仍然一致"的断言。机器路径、时间戳不进合同字段。测试与探针是证据，真实施工必须落在 `src/` 主路径。
