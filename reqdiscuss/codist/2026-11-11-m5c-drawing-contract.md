# M5C：图纸契约提升与两条静态规则修正（2026-11-11）

来源：RUN5 实验（`dispatch/RUN5/report.md`）——`@7` 图纸在真实冷启动里被两条规则判死：
`E_TECH_SUBSET` 143 条（把 `do` 散文里的 `current`/`index`/`seq` 当技术选型）、
`E_CREATED_COVERAGE` 79 条（本图 `created` 覆盖、尚未创建的测试文件也要求方法级 AST）。
操作员 2026-11-11 决定：先做 M5C（契约提升），跑 RUN6 验证七条规则可用，再进 M6 评审。

本文件是 PRD 升版候选：每个 `##` 一条候选需求，编号由 PRD 升版时统一编排。
判据一律用 `cases`（c1、c2…，一条 case 判一件事）。

## 来源与不做的部分（不是需求）

本文件只承担三件事：修正两条误报规则、把 `@7` 的生效点从"可注册"变成"必须注册"。
不做：M6 的评审工具与 rubric（另文件）、M7 的督导运行时、M8 的代码三遍评审。
RUN6 实验方法沿用 `dispatch/RUN5/build5.ps1`：同前缀、同输入、工具字节不变，只变规则。

## 图纸技术选型的判据只认显式声明

图纸的技术选型判据只能比对**显式声明**：图纸层或任务层声明的 tech 集合，必须是
已注册 ARCH `technology[].decision` 或 `build_buy[].chosen` 的子集。判据**不得**从
`do` / `expect` / `criterion` 等自然语言文本抽取"拉丁词"再判——散文里的 `current`、
`index`、`seq`、`payload`、`confirmed_at`、`e2e` 不是技术选型。

拒绝码沿用 `E_TECH_SUBSET`，但输入改为声明集合；未声明 tech 的图纸不判此条（不是默认拒绝）。
现状：RUN5 实测 143 条误报、21 个普通词，一份 89 步的合规图因此过不了门。

判据草稿：c1 图纸 `do` 里出现 `current`/`index` 等散文词、tech 声明为空 → 放行；
c2 声明了未登记的第三方库 → 拒并点名；c3 声明了 ARCH 已登记的库 → 放行；
c4 同一能力两种实现并存 → 拒。

## 本图创建的测试文件不做方法级 AST

`E_CREATED_COVERAGE` 的方法级判据（按 AST 证明测试方法存在）只对**已存在的测试文件**生效。
对由本图 `declarations.created` 覆盖、尚未创建的测试文件，只能判路径归属与创建者不晚于引用者；
方法级证据留给实现阶段的门（执行时自然证明）。文件级判据保持现状（两向都查）。

现状：RUN5 实测 79 条全部是"被引用的测试方法 X 无法证明：文件不存在"，而冷启动第 4 段的
定义就是"实现之前先出图"，两者互斥。

判据草稿：c1 引用的测试方法在其文件已存在且方法真实存在 → 放行；
c2 引用方法、文件由本图 `created` 覆盖但尚未创建 → 放行（只判路径与创建顺序）；
c3 引用方法、文件既不存在也无 `created` 覆盖 → 拒；c4 引用方法、由更晚的任务创建 → 拒。

## `@7` 的生效点提升为强制注册

`codist/drawing@7` 从"可注册"变成"首次注册必须"：`MIN_REGISTERABLE_SCHEMA` 升到 7，
`@6` 及以下首次注册一律拒（`E_CHECK_MISSING /schema`），已注册的 `@6` 图仍可读、可审计、
可收口，不回溯判红。配套：`tests/` 里 16 个文件的 27 处 `@6` 字面量迁到 `@7`；
skill 明写每步 `do`/`intent`/`expect` 与交付物 `produces`|`infrastructure` 二选一；
`docs/capability-baseline.json` 与 `docs/DRAWING-CODES.md` 同步。

验收要附 RUN6 收据：同前缀、同提示词、只换规则与 skill，`drawing check` 能 exit 0，
或剩下的 blocking finding 全部能被逐条解释成真缺陷（不是规则误报）。

现状：`LATEST_SCHEMA=7`、`MIN_REGISTERABLE_SCHEMA=6`，`@6` 是 M6 前的过渡口。

判据草稿：c1 新图 `@6` 首次注册 → 拒；c2 新图 `@7` 首次注册 → 放行；
c3 已注册的 `@6` 图 `check` 不因本规则变红；c4 `@7` 缺少 `do`/`intent`/`expect` → 拒。
