# propose：PRD-0001 rev31 的 AC-141 契约缺口（最小补丁建议）

> 本文件是 worker 的申请，不是对 PRD 的修改。`prd/` 本轮**一字未改**；
> 补丁由督导在下一轮用 PRD 新 revision（rev32）落实并重签。

## 1. 事实：不是 4 条，是 56 条 AC / 117 条 block

派工书写的是「已注册 PRD rev31 里 4 条 manual AC（AC-40 / AC-43 / AC-46 / AC-47）」。
把 AC-141 真正接进 `prd check` 后，实际是：

- **30 条 manual AC** 全部只有 `kind` + `steps`，缺 `why` / `judge` / `due`：
  90 条 `E_AC_UNVERIFIABLE`；
- **26 条 command AC** 不能证明“单条只读判据”：其中 15 条是写操作/未登记只读入口
  （`rotate` / `recover` / `init` / `confirm` / `--write` / 不带 `--stage list` 的
  `drawing check` / 不存在的 `codist.review`、`codist.findings`、`codist.rules`、
  `codist.supervisor` / 会碰账本锁的 `codist.plan --check`），12 条是单条
  criterion 同时写了「合法通过 + 非法拒绝」（AC-64 同时命中两类）：27 条
  `E_AC_UNVERIFIABLE`。

合计 **117 条 block**，去重后 **56 条 AC**（30 manual + 26 command；AC-64 两类都命中）。
原始输出见 `run/03-prd-check.out`（前 40 行）与 `run/03-prd-check.full.out`（完整）。
4 条 M6 的 manual AC 只是其中一部分，不是全部。

## 2. 最小补丁形状

### 2.1 manual 条目

```json
{
  "kind": "manual",
  "steps": ["...原样不动..."],
  "why": "为什么这条判据机器判不了（具体到要人工做什么）",
  "judge": "operator",
  "due": "2026-12-31"
}
```

- 不改 `steps`、`criterion`、需求文字与 `verify.kind`——**这一句只适用于真正保留
  manual 的条目**；§4 标记“应迁 cases/command”的条目按迁移建议改 `verify.kind`，
  不要用 `why` 把可机器检查的判据硬说成“机器判不了”；
- 补完必须 `prd confirm` 重签并升 revision（内容摘要变了）；
- 不给存量 AC 开豁免、不降级成 warning、不写 legacy 列表。

### 2.2 command 条目

- **写操作**：把写操作挪进 `setup` 或夹具，验收命令只留只读面
  （`verify` / `check` / `--stage list` / `--check`）；
- **一条命令两个判据**：改成 `cases`，每条 case 一条独立命令、各自有 `id` 与
  `expect_exit`，`criterion` 逐字点名每个 id；正例与反例不得共用同一条命令；
- 不改 `criterion` 的正反语义来绕过判定。

`judge` 按判据归属分两类：需要操作员动作/确认的用 `operator`，由独立评审或
校验器行为观察判的用 `reviewer`；`due` 统一 `2026-12-31`（与
`dispatch/*/manual.jsonl` 现有 due 口径一致）。若督导要更细的身份，按 AC 原文调整。

## 3. 4 条 M6 manual AC 的具体建议值

| AC | 原文（criterion） | 建议 `why` | `judge` | `due` |
|---|---|---|---|---|
| AC-40 | 首次接入时规则块被写进用户项目规则文件并请用户确认。 | 「用户是否被要求确认、未确认是否停工」只能由人看到提示并回应来判，单条只读命令判不了。 | operator | 2026-12-31 |
| AC-43 | 进度报告是纯表格、不含代码块。 | **不建议保留 manual**：这是文档结构检查，机器可判。若督导坚持暂留 manual，why 只能写“版式观感要人看一眼”，但这不构成“机器判不了”的充分理由；建议直接迁 cases：setup 跑 `plan --write`，c1 断言无代码围栏、c2 断言六档状态都出现。 | operator | 2026-12-31 |
| AC-46 | 规则块写到项目实际在用的那个文件，且重复注入不留第二份。 | 「写到项目实际在用的文件」与「重复注入不留第二份」要在真实项目文件上人工核对，单条只读命令判不了。 | operator | 2026-12-31 |
| AC-47 | 五片 skill 与一片路由齐全，每片能整篇读完，且一次只加载一片。 | 「整篇读完」与「一次只加载一片」是 agent 的阶段行为；机器只能判清单与行数，判不了实际加载行为，要人看会话。 | operator | 2026-12-31 |

## 4. 其余 26 条 manual AC 的建议值

`due` 统一 `2026-12-31`。`why` 都按「这条判据要人工做什么才能判」写；
「形态建议」列说明是否应改判成 `cases`/`command`（评审 r1 的 P2：不要把可机器
检查的条目硬说成“机器判不了”）。

| AC | 里程碑 | 建议 `why` | `judge` | 形态建议 |
|---|---|---|---|---|
| AC-02 | M1 | 删快照后启动与全量回放等价、且不新增 `system.recovered`，要真跑督导并比对两次账本状态。 | operator | `cases`：setup 删快照/启动，c1 比状态、c2 查事件 |
| AC-05 | M1 | 越权事件被拒且拒绝留痕，要切 worker 角色尝试写入并看账本。 | operator | `cases`：setup 切角色，c1 断言拒绝、c2 断言留痕 |
| AC-07 | M1 | 冷启动与 HEAD 损坏两种状态要人工改文件后启动观察。 | operator | `cases`：两条 case 各自造一种状态 |
| AC-11 | M3 | 依赖 `accepted` 与下游 `pending` 的差别要真跑任务状态机并看账本。 | operator | `cases` |
| AC-14 | M3 | 一次派工落 `dispatch.requested` / `dispatch.ended`、且不落耗时字段，要看账本事实。 | reviewer | `cases`：setup 派工，c1 查两条事件、c2 查无耗时字段 |
| AC-15 | M3 | note 在 5 秒内被督导接手且 worker 不停轮，要真跑一轮并看时序。 | operator | 保留 `manual`（时序依赖真实会话）或注入时钟的 `cases` |
| AC-17 | M7 | 会话交接后接班者能读回前任判断，要真做一次交接并用接班会话读账本。 | operator | 保留 `manual`（真实会话交接） |
| AC-19 | M8 | 架构纪律未确认时 pass 3 不开，要人工在未确认项目上发起评审并看产出。 | reviewer | `cases` |
| AC-25 | M8 | 重复校验字节一致、失败不写 json，要连跑两次并比对字节。 | reviewer | **应迁 `cases`**：setup 连跑两次，c1 比字节、c2 造非法 finding 断言不写 json |
| AC-33 | M1 | 删任务 `deliverables`/`expected` 后校验拒绝，要人工改图并看 finding。 | reviewer | **应迁 `cases`**：setup 删字段，c1 断言 `E_FIELD_MISSING`、c2 断言不写产物 |
| AC-34 | M1 | 结构错短路、其余一次给全、且不写产物，要人工造错图看输出与工作树。 | reviewer | **应迁 `cases`** |
| AC-37 | M1 | supervisor 代确认缺 `capability_ref` 的拒绝要看真实身份与账本事实。 | reviewer | `cases` |
| AC-44 | M3 | 升 revision 丢弃已受理任务被拒，要真派工一次再改图看账本。 | reviewer | `cases`：setup 派工/改图 |
| AC-45 | M7 | 交接只换会话、循环不停，且接班者能读回前任摘要，要真做一次交接看账本。 | operator | 保留 `manual`（真实会话交接） |
| AC-50 | M3 | repair 自动产出新 revision 且旧产物/已受理任务都在，要真跑 amend。 | reviewer | `cases` |
| AC-51 | M3 | 越界 repair 被拒、改 scope 转操作员，要人工造越界 traces。 | reviewer | `cases` |
| AC-52 | M3 | scope 增删、`removed_refs[]` 与已受理任务引用范围，要人工改 scope 并看记录。 | reviewer | `cases` |
| AC-53 | M3 | 跨图任务依赖与顺序，要真注册两张图并派工验证。 | reviewer | `cases` |
| AC-54 | M1 | PRD 升版后旧图仍通过、旧图升版必须重钉，要跨两次注册观察。 | operator | `cases` |
| AC-55 | M2 | 改图预算到顶转人工、调上限有事件且不追溯历史，要真改图并看账本。 | operator | `cases` |
| AC-56 | M3 | superseded / deferred / skipped 三条退役语义，要真改任务状态并看下游。 | reviewer | `cases` |
| AC-57 | M1 | 未定义术语被拒并点名，要人工造 PRD 看 finding。 | reviewer | **应迁 `cases`** |
| AC-58 | M1 | 字段无需求认领 / `intent` 闭集 / `prerequisite` 闭集三处拒绝，要人工造图。 | reviewer | **应迁 `cases`** |
| AC-59 | M1 | 步骤引用后置任务创建的入口被拒，要人工造两张任务的创建顺序。 | reviewer | **应迁 `cases`** |
| AC-60 | M1 | 干跑记录缺失 / 缺口未处置时签不成，要人工造记录并看拒绝。 | reviewer | **应迁 `cases`** |
| AC-61 | M1 | baseline 任务不能跳评审直接 accepted，要真写事件并看状态链。 | reviewer | **应迁 `cases`** |

## 5. 26 条 command AC 的建议修法

| AC | 现命令 | 问题 | 建议 |
|---|---|---|---|
| AC-06 | `codist.ledger rotate --force` | 写操作（切段） | 迁 `cases`：setup `rotate --force`；c1 用只读命令/文件断言“存在归档段”，c2 断言 `current` 为空（保留原判据，不能只跑 `verify --full`） |
| AC-13 | `codist.supervisor dry-run --ticks 1` | 模块不存在且未登记为只读入口 | 若 `dry-run` 确实只读，交付该模块并把它登记进只读能力表；否则改成 `cases`/现有测试命令 |
| AC-18 | `codist.review check reviews/RV-0007` | `codist.review` 模块不存在，无法证明只读 | 交付模块并登记 `check`；或改成现有 `unittest` 证据 |
| AC-21 | `codist.review render reviews/RV-0007 --check` | 同上 | 交付模块并登记 `render --check`；或改用现有测试 |
| AC-23 | `codist.review check reviews/RV-0007 --blast` | 同上 | 同 AC-18 |
| AC-26 | `codist.findings --severity p2 --open` | `codist.findings` 模块不存在，未登记只读 | 交付只读 viewer 并登记；或改用现有测试 |
| AC-31 | `codist.drawing check drawings/DRW-0001.md` | full 会写产物/事件 | 改 `--stage list`；若必须证明 full 落盘，setup 跑 full，`command` 只读断言产物 |
| AC-41 | `codist.rules check` | `codist.rules` 模块不存在，未登记只读 | 交付模块并登记 `check`；或改用现有测试 |
| AC-42 | `codist.plan --check` | `--check` 仍会取账本锁；锁文件缺失/为空时创建或写入 `ledger/.lock` | 先把 `plan --check` 改成不取锁的只读读取面并补测试；在那之前它不算只读判据 |
| AC-65 | `codist.plan --check` | 同上 | 同 AC-42 |
| AC-64 | `codist.ledger recover` | 写操作 + criterion 同时写成功/被拒 | 写进 `setup`；拆 `cases`，一条断言成功只写一条、一条断言 worker 写入被拒 |
| AC-66 | `codist.ledger rotate --force` | 写操作 | 迁 `cases`：setup 连续两次 `rotate --force`；c1/c2 分别断言两次退出码与“不产生新段”，保留原判据 |
| AC-127 | `codist init demo` | 写操作（建骨架） | 写进 `setup`，验收命令改读骨架的只读命令 |
| AC-129 | `codist prd confirm ...` | 写操作（签名） | 写进 `setup`，验收命令改 `prd check` |
| AC-130 | `codist.claims init --write` | 写操作（写 claims） | 写进 `setup`，验收命令改 `claims check` |
| AC-74 | `unittest tests.test_entrypoint_owner` | criterion 同时有放行/被拒 | 拆 `cases`，每条 case 一个独立测试方法 |
| AC-81 | `unittest tests.test_deliverable_trace` | 同上 | 拆 `cases` |
| AC-84 | `unittest tests.test_milestone_l0` | 同上 | 拆 `cases` |
| AC-88 | `unittest tests.test_drawing_selfproof` | 同上 | 拆 `cases` |
| AC-89 | `unittest tests.test_anchor_digest` | 同上 | 拆 `cases` |
| AC-90 | `unittest tests.test_artifact_closure` | 同上 | 拆 `cases` |
| AC-97 | `unittest tests.test_req_atomicity` | 同上 | 拆 `cases` |
| AC-100 | `unittest tests.test_blind_extraction` | 同上 | 拆 `cases` |
| AC-109 | `unittest tests.test_resolution_chain` | 同上 | 拆 `cases` |
| AC-111 | `unittest tests.test_arch_selection` | 同上 | 拆 `cases` |
| AC-120 | `unittest tests.test_arch_unblock` | 同上 | 拆 `cases` |

> 说明：`unittest` 的测试文件本身通常是只读的，但“一个测试模块一次退 0”承载
> 正反两类判据时，失败时说不清是哪条判据；AC-141/c1 要求拆成 `cases`，判据的
> 粒度就是 case 的粒度。这不是说这些测试写仓库，而是说一条 `command` 不能同时
> 承载两个判据。迁移时每条 case 必须保留原 criterion 里的判据，不能用一个
> `verify --full` 顶掉“归档段/current 为空/连续两次切段”等具体断言。

## 6. 不做什么

- 不改 `prd/PRD-0001.md`、不改 `prd/REGISTRY.json`、不重签、不升 revision。
- 不把 `manual` 改成 `command`/`cases` 来绕门；也不把写操作留在 `command` 里。
- 不在校验器里按 `ac_id`、注册状态、PRD revision 开任何豁免。
- 不把 `E_AC_UNVERIFIABLE` 降级为 warning。
