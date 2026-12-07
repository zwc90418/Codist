# Codist 修复与演进方案（证据校准版）

> **结论**：不按原分支的 28 项 / 6 Wave 清单直接开工。先修“主干不可用、门禁失真、棘轮诱发规避”三类止血问题，再把架构意识从形式审查改造成每次代码施工都自动消费的运行时上下文。
>
> **产品目标**：让编程基础薄弱的用户也能借助 Codist 驾驭中大型项目；AI 每次写代码都知道“项目整体怎么分层、当前模块在哪里、能依赖谁、改坏了谁、未来交给谁”，而不是只完成眼前一个 task。
>
> **状态**：建议稿，不授权施工；不修改 PRD / ARCH / 图纸 / 账本，不恢复 DRW-0064/T01，不合并当前未提交 WIP。
>
> **日期**：2026-12-06

## 1. 输入与证据边界

本方案基于以下材料，但把“审查结论”与“已复现事实”分开：

- 分支 `origin/docs/master-remediation-plan`，最新提交 `ff46dd23`：
  - [总方案](https://github.com/zwc90418/Codist/blob/ff46dd23/docs/MASTER-REMEDIATION-PLAN.md)
  - [M1–M10C 详细审查台账](https://github.com/zwc90418/Codist/blob/ff46dd23/docs/MILESTONE-AUDITS-M1-M10C.md)
- 干净公共基线 `2246982d25847e6772893d561e75bcba52f85963` 的实跑复现。
- 当前工作树的未提交 WIP：用于识别“已经修过、不要重复修”的项，不作为可直接合入主干的产品基线。
- 既有项目纪律与债务记录：`AGENTS.md`、`docs/M10-BACKLOG.md`、`docs/TODO.md`、`prd/PRD-0001.rev53.md`。

**证据口径**：

1. 有命令输出、源码行号或可复现探针的，标为“已证实”。
2. 只有审查报告描述、尚未复现的，标为“待验证”，不直接当成施工依据。
3. 当前 WIP 已修但未进入公共主干的，标为“已修待整合”，只能从干净分支重放最小补丁，不能整包合并 WIP。

## 2. 先校准原方案：哪些属实，哪些需要改口径

### 2.1 已证实且应优先处理

| 问题 | 证据 | 判断 |
|---|---|---|
| 公共主干督导链断裂 | 干净基线 `{python} -m codist.supervisor --help` 退 1，缺 `supervisor_resume`；`arch check` 缺 `supervisor_resume.py` / `supervisor_recovery_projection.py` | **P0 止血** |
| 影响面、评审债、PRD 扫描、授权清单红灯 | `impact check` 报 `E_IMPACT_PRD_FLOOR`；`review_debt check` 缺 DRW-0056/0058–0064；`prd_revision scan` 被候选草稿击穿；`grant list` 多组冲突 | **P0，但性质不同，不能一律删数据求绿** |
| M10 收口时间门被跳过 | 基线 `closure.py` 用字符串比较 `milestone >= "M7"`，`M10` 实际得到 `now=None` | **P0 逻辑缺陷** |
| claims 非严格路径崩溃 | `target=["REQ-1"]` 触发 `TypeError: unhashable type: 'list'` | **P0 输入健壮性** |
| portability 坏编码崩溃 | 真实 tracked 文件集扫描遇 UTF-16 文件退 3，后续泄漏检查被中断 | **P0 门禁真实性** |
| 动态执行与运行期 monkey-patch | `review_channel.py` 用字符串 `exec(..., globals())` 注入函数，并修改 `ChannelAdapter` / `review_report`；host review 再用 `python -c` 打补丁 | **P0 纪律对抗** |
| 语义门禁失明 | 当前 `codist.arch check` 可退 0，但 `exec`、monkey-patch、分号压行仍存在；说明现有门禁只看物理行数与部分结构 | **P0 门禁真实性** |
| 棘轮诱发语法变形 | 多个 supervisor 文件精准顶到行数上限，存在大量 `;` 多语句压行；`docs/M10-BACKLOG.md` 已记录“加一行注释也要改 ARCH”的摩擦 | **P0 机制跑偏** |
| 历史收口被当前在研债务连坐 | `closure check` 前置调用全仓评审债门，后续新图阻断已收口里程碑复核 | **P0 门禁语义错误** |
| 外部空项目被自举假设拒绝 | `arch_model.py` 硬编码 `src/codist`，全 `planned` 新项目无模块可读 | **P1 外部可用性** |

### 2.2 当前 WIP 已修或部分修，不能重复施工

| 项 | 当前状态 | 处理 |
|---|---|---|
| `supervisor --help`、`arch check`、`impact check` | 当前 WIP 已退 0 | 从干净分支重放最小补丁与测试，不合并整个 WIP |
| M10 收口 `now` 传递 | 当前 WIP 已改为始终传 `now`，并引入锁内有效时间视图 | 只移植可独立验证的最小修复；T01 的并发/时间视图变更另行验收 |
| `submit.py` 720/712 棘轮超限 | 当前 WIP 的 ARCH rev75 已给 720 额度 | 不把“拆到 650 行”当第一优先级；先加反规避检查，再按触达热点渐进拆分 |
| 缺当前账本段的篡改码 | 当前 `ratchet_inputs.py` 已对“目录存在但 current 缺失”抛 `E_SEGMENT_TAMPERED` | 只补回归测试，不重写 |
| claims strict 单元素数组 | strict 路径已拒绝列表目标，但普通 `_check_entry` 仍会崩溃 | 统一入口归一化并补普通路径测试 |
| review bridge F-02/F-12 | 当前 WIP 已有 128 条目扫描上限与 256 运行态表淘汰代码及用例 | 不照旧审计重修；只补干净分支回归 |

### 2.3 原方案中证据不足或表述不准确的部分

| 原表述 | 校准 |
|---|---|
| “106 项问题、33 个 P0” | 这是分支审查台账的分级统计，不等于 106 个均已独立复现；本方案只采纳已证实或可直接验证的项 |
| “1466 处分号” | 基线实际 tokenize 到约 2001 个分号 token、34 个文件；数量不是重点，重点是**为卡行数而压行** |
| “claims init 生成 @1 会被 strict 拒绝” | 不成立；`claims_store.SCHEMAS` 接受 @1/@2。真正的问题是普通路径列表 target 崩溃与默认项目名硬编码 |
| “ARCH focus 重排自拒” | 在基线 `review_checks.py` 未找到对应逻辑，暂列待验证，不优先施工 |
| “prd_revision 漏传 now，传 utc_now_ms 即可” | 药方存疑；`review_checks.gates.now` 不负责补 `artifact.object_at`，应先复现缺字段路径再修 |
| “supervisor_bundle 剥离全局架构” | 不准确。`supervisor_bundle.py` 是代码包生产者；真正渲染 worker 提示词的是 `worker_prompt.py` |
| “代码 worker 完全没有架构上下文” | 夸大。`worker_prompt.code_evidence()` 已带相关组件、层、模块和禁止边；缺的是**全局地图、上下游真实接口、复用索引、影响锥和未来边界** |

### 2.4 关键源码锚点（当前工作树）

| 机制 | 锚点 |
|---|---|
| 代码 worker 上下文与提示词渲染 | `src/codist/worker_prompt.py:260-278, 376-397` |
| code 只含 L1/L2 与当前任务切片的契约 | `prd/PRD-0001.rev53.md:5709-5727`（`AC-186`） |
| 动态执行与猴子补丁 | `src/codist/review_channel.py:812-832, 835-848` |
| 物理行数棘轮 | `src/codist/arch_review.py:308-350` |
| 评审债重复遍历 | `src/codist/review_debt.py:1050-1055` |
| 历史收口前置全仓债务门 | `src/codist/closure.py:1346-1350, 1388-1393` |
| claims 普通路径 target 崩溃 | `src/codist/claims_check.py:112-123` |
| portability 坏编码中断 | `src/codist/portability.py:262-268` |
| 外部空项目自举假设 | `src/codist/arch_model.py:58-68` |

## 3. 总原则：把架构从“审查仪式”变成“运行时输入”

原方向是对的，但执行方式要改：

1. **架构意识必须在写代码的当下出现**，不能只存在 ARCH 文档或设计阶段评审里。
2. **机器负责全局不变量**：层方向、禁止依赖、写权、时间、并发、接口复用、影响测试。
3. **reviewer 负责设计判断**：只在架构边界改变时评审设计，不要求每个代码 task 再写一遍架构作文。
4. **棘轮是债务预警，不是行数游戏**：禁止用动态执行、猴子补丁、分号压行等方式绕过。
5. **小步可逆**：每个工作包独立测试、独立评审、独立提交；不做全仓格式化、全仓拆模块、全量 PRD/ARCH 重写。
6. **门禁必须说真话**：坏编码、缺评审、历史债务要变成清晰 finding，不能崩溃、刷屏或用删除历史求绿。

## 4. 推荐优先级与工作包

优先级定义：

- **P0**：不修就会继续破坏主干、掩盖问题或诱发规避。
- **P1**：直接兑现“每次写代码都有全局架构意识”。
- **P2**：外部项目与小白体验完善，放在核心机制稳定之后。

工程量：**S ≈ 0.5–1 天，M ≈ 1–3 天，L ≈ 3 天以上**；以下为可控增量，不是要求一口气铺开。

| 顺序 | 工作包 | 优先级 | 工程量 | 核心产出 | 依赖 |
|---|---|---:|---:|---|---|
| 1 | **HP-01 干净主干恢复** | P0 | M | 从 `2246982d` 开独立 hotfix 分支，重放缺失恢复链与测试；CI 导入/架构冒烟 | 无 |
| 2 | **HP-02 删除动态执行与猴子补丁** | P0 | S–M | 正规模块承载 host review 引导与 argv 守卫；AST 禁止新增 `exec/eval` 和运行期替换 | HP-01 |
| 3 | **HP-03 棘轮 v2：反规避而非只数行** | P0 | M | 行数 + AST 语义指标；只拦新增/恶化；存量登记债务，不全仓重排 | HP-02 |
| 4 | **HP-04 评审债与历史收口说真话** | P0 | S | 按 drawing_id 去重；历史收口按收口快照复核；当前在研债务仍阻断当前收口 | HP-01 |
| 5 | **HP-05 崩溃、时间与输入止血** | P0 | S | M10 数值里程碑与时区；claims target；portability 坏编码继续扫描 | HP-01 |
| 6 | **HP-06 全局架构罗盘 MVP** | P1 | M | 每次代码派工自动注入有界、确定性、可预览的架构上下文 | HP-03 |
| 7 | **HP-07 纠正评审角色，取消形式主义** | P1 | S | 代码 worker 不再写架构设计审查；ARCH 变更才做独立架构评审 | HP-06 |
| 8 | **HP-08 依赖锥自动回归门** | P1 | M | 由 ARCH 反向依赖 + 现有 impact_cone 计算受影响测试并强制复跑 | HP-06 |
| 9 | **HP-09 外部项目解耦** | P1/P2 | M–L | source_roots/project_name 配置；greenfield 全 planned；文档评审冷启动 | HP-04/05 |
| 10 | **HP-10 小白决策收件箱与向导** | P2 | L | 3 张人话决策卡、受控 fastlane、可选 dashboard | HP-06/09 |

**推荐第一批只做 HP-01 ~ HP-05。** 这批约 3–5 个独立提交，先让主干可信、门禁不骗人、棘轮不再奖励规避。完成前不启动 M10C 新功能、不恢复 T01、不做 dashboard/autopilot。

## 5. P0 工作包规格

### HP-01：干净主干恢复

**问题**：公共主干文档/账本已引用恢复模块，但源码与测试未合入，导致督导 CLI 全面 ImportError。

**最小修复**：

1. 从 `2246982d` 创建独立 hotfix 分支，不以当前 WIP 为合并基线。
2. 从当前 WIP 提取并重放以下文件的最小补丁：
   - `src/codist/supervisor_resume.py`
   - `src/codist/supervisor_recovery_projection.py`
   - 对应恢复边界测试
   - 仅为恢复导入所需的 wiring 改动
3. 不通过把 ARCH 中 `existing` 改回 `planned` 来掩盖缺文件；那会制造新的蓝图谎言。
4. 增加 CI 冒烟：干净 clone 后执行 `codist.supervisor --help`、`arch check`、`ledger verify --full`；`impact check` 待 HP-05 补齐机器推导下限后再纳入。

**验收**：

- 干净 Linux/Windows clone 均无 ImportError。
- `arch check` 不再报缺失模块。
- 恢复模块单测、导入冒烟、现有督导测试通过。
- 不夹带 T01 的账本时间视图、派工修复或文档升版。

### HP-02：删除动态执行与猴子补丁

**问题**：`review_channel.py` 为压缩行数，把安全函数塞进字符串 `exec`，并在导入时修改 `ChannelAdapter` 与 `review_report`；host review 还通过 `python -c` 动态生成引导脚本并 monkey-patch 模块。静态分析、测试替换和安全审计因此失效。

**最小修复**：

1. 新增正规模块 `channel_argv_guard.py`，把 `_unsafe_cli_argv` 写成普通函数。
2. 新增普通 host 引导入口（例如 `{python} -m codist.review_host`），用参数传递 code root、meta output、prior hash、fake answer 等；删除 `python -c` 动态脚本。
3. 删除 `_install_inproc_hooks()` 对 `sys.modules` 的修改；守卫、取消、时钟、prior receipt 全部显式注入。
4. 在架构检查中新增 AST 规则：业务/评审生产路径不得新增 `exec()` / `eval()` 调用，不得运行期替换已导入模块的方法。隔离执行器 `test_isolation.py` 对受限 `-c` 的 `exec(compile(...))` 列入显式 allowlist，并加审计测试；`compile(source, ..., "exec")` 的 mode 字符串不是动态执行，不能误杀。
5. 保留并补足安全测试：unsafe argv 拒绝、取消传播、config digest 漂移、prior receipt 绑定、host review 正常完成。

**验收**：

- 业务/评审生产路径无动态 `exec()` / `eval()` 调用；隔离执行器的受限用法只在 allowlist 内存在。
- 无 `_install_inproc_hooks` 或等价业务/评审运行期 monkey-patch。
- host review 在真实子进程中走普通模块入口，行为与旧路径一致。
- 反例测试证明绕过守卫会失败。

### HP-03：棘轮 v2——反规避，而不是制造新的行数游戏

**问题**：现行棘轮主要看物理行数。它能提醒上帝文件，却也会诱导 worker 用分号、动态执行、猴子补丁把逻辑藏进行数里。当前 WIP 仍有 51 个文件语义余量为 0、34 个文件顶到基线锚；`docs/M10-BACKLOG.md` 已明确记录“修门禁本身要先升 ARCH”的摩擦，且把“全仓立即拆分”列为明确不做。

**最小修复**：

1. **保留行数棘轮**作为规模信号，但取消“唯一指标”地位。
2. 新增 AST 语义度量，按文件/函数记录：
   - 单物理行简单语句数（分号多语句压行）；
   - `exec` / `eval` 动态执行；
   - 函数圈复杂度、最大控制流嵌套、参数个数；
   - `except Exception: pass` 吞异常；
   - 运行期 monkey-patch。
3. 门禁采用“**新增或恶化才阻断**”：
   - 新 `exec/eval`、新 monkey-patch：直接阻断；隔离执行器等已登记 allowlist 路径例外。
   - 新分号压行：阻断；复杂度/嵌套/参数先告警或要求限期债务，不一次性硬上全部阈值。
   - 存量违规：一次性生成基线，owner + due + 修复动作，禁止今天宣布“全仓 0 分号”导致大面积格式化。
4. 只拆分**本轮触达且新增逻辑放不下**的热点；不为凑行数重排无关代码。
5. 修复/明确 `ratchet.allocated` 的第二次分配死口，避免每次小修都靠 ARCH 升版结算。

**验收**：

- 注入 `a=1; b=2` 压行、`exec`、猴子补丁分别触发新码。
- 存量基线不变时 `arch check` 不因历史分号整体变红。
- 正常拆模块、加测试、加注释不需要伪造额度。
- 变更集不含全仓格式化。

### HP-04：评审债与历史收口说真话

**问题**：`review_debt.py` 按 `(drawing_id, revision)` 遍历，同一图多版本重复刷屏；`closure check` 对历史已收口里程碑也无条件跑当前全仓债务门，导致后续在研图纸连坐历史收口。

**最小修复**：

1. 覆盖检查按唯一 `drawing_id` 去重；版本差异仍保留在详情，不重复顶层 finding。
2. 区分两种口径：
   - **当前收口 readiness**：必须检查当前所有已注册、在研图纸的评审债务。
   - **历史收口 replay**：按该里程碑收口时的图集、ARCH pin、收口投影与事件摘要独立复核，不被后续新图阻断。
3. 缺少评审记录的图纸必须显式登记债务或补真实评审；禁止生成假 review、假 independence、假哈希。
4. `PROGRESS.md` 由工具重生成，历史已收口图纸继承终态，不再显示“全部未开工”。

**验收**：

- 同一图纸只出现一条 coverage finding。
- `M1/M2` 历史复核不被 `DRW-0056` 等后续图纸连坐。
- 当前 `M10B/M10C` 仍被真实未清债务阻断。
- 不删除历史事件、不重写旧收口投影。

### HP-05：崩溃、时间与输入止血

**最小修复**：

1. `closure` 里程碑编号数值化：`M10 >= M7` 为真；日期统一用显式时区的日历日，不依赖字符串字典序。
2. `claims_check` 在普通与 strict 入口统一归一化 target：字符串或单元素列表；多目标、空目标、非字符串给稳定 finding，不抛 `TypeError`。
3. `portability` 遇非 UTF-8 文件记录 `E_PORT_ENCODING` 并继续扫描其余文件；退出码表达“有阻断”，不是解释器崩溃。
4. `prd_revision` 候选文件匹配收紧到规范图名；候选草稿移到非正本目录或删除，不能让扫描器把草稿当正式图。
5. `impact` 下限由 `impact prd-candidates` 机器推导补齐，不手改影响面 JSON；补齐后 `impact check` 才纳入 CI。
6. `grant` 冲突、历史报告哈希漂移、PRD rev44 追认等治理项单列处置；不得用撤销授权、改报告字节或补假确认洗绿。

**验收**：上述每个问题都有最小复现用例和修复后回归；干净基线命令不再出现未捕获异常。

## 6. P1 核心：全局架构罗盘（HP-06）

### 6.1 现状与缺口

`worker_prompt.code_evidence()` 已经向代码 worker 提供：

- 当前 task 与关联 REQ/AC；
- 本图模块、ARCH 模块；
- 相关组件与层；
- 与本 task 有关的禁止边。

但 worker 仍看不到：

- 整个项目的分层全景与当前模块坐标；
- 上下游模块真实公开接口；
- 哪些符号应该复用，哪些已经存在；
- 本次改动会影响哪些模块和测试；
- 哪些模块即将移交、哪些决策有推翻条件。

因此“全局架构意识”目前主要依赖模型自觉，这正是小白用户最不可靠的部分。

### 6.2 契约前置与最小实现

**契约前置**：现行 `AC-186` 要求 code worker 只含 L1/L2 与当前任务切片，禁止整图或其他任务正文。罗盘必须是“机器生成的、有界的当前任务架构投影”，不能塞原始 ARCH/PRD/整图。正式落地前需新增 REQ/AC 或修订 `AC-186` 措辞；**不塞进 DRW-0064/T01，也不借用 T02 的谱系范围。**

实现拆成两层：

- 新增 `arch_compass.py`（service，纯函数，schema `codist/arch-compass@1`）；
- 新增 `arch_compass_io.py`（io，只读已注册 pin 与 allowlist 源码）；
- 在 `worker_prompt.code_evidence()` 后、`render_worker_prompt()` 中注入独立 `Architecture Compass` 段；
- `supervisor_preview` 与真实派发复用同一渲染入口，保留现有“preview == 实际 prompt”强校验；
- `worker_prompt.py`、`supervisor_preview.py`、`supervisor_bundle.py` 当前均顶在约 400 行，先做净零委托或拆模块，禁止再用分号压行塞实现。
- 新增模块走既有 `arch.module.provisional` / 注册流程，不手改 ARCH 机器块。

罗盘输入只来自权威 pin：

- 已注册 ARCH，而不是工作区未注册 ARCH；
- 当前已注册图纸与 task；
- task 写集、有效 `handover`、当前 owner、ADR/revisit；
- 源码 AST 的公开符号索引（MVP 先复用现有源码路径解析；外部 `source_roots` 配置化留到 HP-09）；
- 现有 `impact_cone` / ARCH 反向依赖与 `arch_headroom`。

### 6.3 罗盘内容（固定七段）

1. **Authority**：ARCH/PRD/drawing pin、`compass_digest`、`source_fp`、生成器版本。
2. **Project map**：层顺序与允许依赖方向；组件按层分组并给模块数，不贴 req_refs 长表或 ADR 全文。
3. **You are here**：当前模块 → component/layer/path_prefix，本任务职责与变更原因。
4. **Dependency boundary**：当前层允许依赖集合、用补集表达的禁止层、本任务 forbidden_edges。
5. **Neighbors**：仅直接上游/反向依赖，最多 6 个模块、12 个公开符号；Python AST 提取函数/类签名与首行 docstring，不贴函数体。
6. **Ownership & future**：仅有效 handover 与当前 owner；相关 ADR 推翻条件和下一阶段边界。未生效/未来移交不注入。
7. **Budget & gaps**：当前文件行数余量、解析失败/unsupported、omitted 数量与 digest；复用 `arch_headroom.headroom()`。

### 6.4 预算、确定性与实际使用验证

- 单块目标 **800–1500 tokens**，硬限 **6 KiB UTF-8**；所有集合排序。
- 超预算按固定优先级截断，并写 `omitted` 数量；绝不把截断后的签名冒充完整签名。
- 绑定 `arch_hash + drawing_hash + ledger_head + source_fp`；prepare 后相关源码漂移必须拒绝或重做，不能带旧罗盘开工。
- `supervisor preview` 与实际派工必须渲染同一块；custom/adhoc 也不能删改 Compass。
- L1 仍 ≤1 KiB，L2 空态仍缺席；罗盘是独立段，不挤占 L1/L2。
- 缺失/失效 ARCH 阻断代码派工；AST 符号缺失只告警，不允许模型编造接口。
- 禁止注入密钥、绝对路径、完整源码、其他 task 正文和无关模块正文。

**不要求 worker 自证“我读过罗盘”**。实际使用由机器在真实 diff/工作树上验证，并写入 host `code_facts.architecture`，在 `review_lenses.prescreen()` 调 LLM 前硬拦：

- 禁止层 import；
- 调用的邻居符号不存在；
- 直接调用 arity 不匹配；
- 重复 API 候选至少产出 finding。

邻居使用数为 0 本身不失败；只有任务 wiring/AC 明确要求复用时才要求命中，避免制造新的形式主义。

### 6.5 验收

- 每个代码 worker prompt 恰有一个罗盘，≤6 KiB，含七段与 digest；无其他 task 正文、原始 ARCH/PRD、密钥、绝对路径/主机名。
- 同输入逐字节一致；ARCH pin 或相关源文件变化则 digest 变化；prepare 后源漂移被拒绝。
- preview == 实际 prompt；custom/adhoc 不能删改 Compass。
- 变异测试：禁止层 import、不存在符号、直接调用 arity 错均在调 LLM 前被 architecture gate 拦；合法复用放行；重复 API 产出 finding。
- 不新增 worker 手工架构审查表，不要求用户粘贴架构。
- 小白可用性测试：受试者不看全仓代码，也能说出当前模块该依赖谁、不能依赖谁、改动影响谁。

## 7. HP-07：纠正评审角色，取消形式主义

当前把“架构设计审查”下沉到每个代码 task，成本高且容易变成填表。推荐改为：

| 角色 | 何时工作 | 输入 | 输出 |
|---|---|---|---|
| 操作员 | 需求/架构关键决策 | 人话选项、成本、后果 | 确认或否决 |
| 架构 worker | 新建或修改 ARCH | PRD、现状 AST、约束、非专家问答 | 全局设计、ADR、边界与推翻条件 |
| 代码 worker | 每次代码施工 | 任务 + **架构罗盘** + 禁止边 + 影响锥 | 代码、测试、影响说明；**不写架构设计审查作文** |
| reviewer | 代码评审；ARCH 变更时追加架构评审 | diff + 罗盘 + 机器 finding | 代码正确性、契约一致性、边界例外 |
| supervisor | 每个 tick | 账本、队列、门禁 | 机械推进；不代替 reviewer 做语义判断 |

**具体改动**：

1. 代码 task 的完成条件删除“架构设计审查”类形式产物，改为：
   - 未越层；
   - 未新增重复工具；
   - 公开接口与罗盘一致；
   - 影响测试已跑；
   - 若突破边界，先 propose，不自行改 ARCH。
2. ARCH 没有变化时，reviewer 不重新评价整体架构，只核对本次 diff 是否遵守已有架构。
3. ARCH 变化时，仍保留独立评审、非专家问答、ADR 和操作员确认，不能借“去形式化”取消设计治理。
4. 机械检查由工具完成：层方向、禁止依赖、符号存在/arity、重复 API、时间、并发、写权、影响测试；结果进入 host facts，由 prescreen 在调 LLM 前硬拦。
5. 不要求 worker 提交“我已读罗盘”清单，也不要求邻居 API 使用数达到某个配额；只验证可观察行为。

**验收**：一个不修改 ARCH 的普通代码 task 不再被要求产出架构设计报告；一个修改层边界的 task 仍会被强制走架构评审。

## 8. HP-08：依赖锥自动回归门

**问题**：新里程碑改坏旧里程碑测试，往往到收口才发现。

**最小实现**：

1. 复用现有 `impact_cone` 与 ARCH 模块依赖图，计算当前改动的反向依赖闭包。
2. `submit` / drawing close 时输出“受影响测试集合 + 选择理由”。
3. 强制复跑受影响测试；确实无法运行时走现有证据豁免，不允许静默跳过。
4. 第一版只支持 Python 标准库测试发现；不做多语言扫描器。

**验收**：修改共享模块后，依赖它的历史测试必须被选中；修改无下游模块时不应全仓重跑；变异测试证明选择器能抓住真实回归。

## 9. HP-09：外部项目解耦（在核心稳定后）

优先做三件直接影响小白接入的事：

1. **配置化项目根**：`source_roots`、`project_name` 从现有权威配置入口 `.codist/agents.json`（或其后继统一配置）读取，不新建第二份配置真相；删除 `src/codist`、`reqdiscuss/codist`、固定 rev 的硬编码。
2. **Greenfield 首版**：允许全 `planned` 模块注册首版 ARCH；收口时再检查落盘与转正，不能要求空项目先有源码。
3. **文档评审冷启动**：提供作者通道 CLI/配置；文档评审绑定剥离 confirmation 后的规范化内容哈希，避免 `prd confirm` 一改字节就 stale。

`focus` 重排、首图 `(rev1, rev1)` bootstrap 等先复现再修，不按报告直接改。

**验收**：从空目录创建一个 Python 项目，完成需求 → PRD → ARCH → 里程碑 → 图纸 → 代码 → 收口，全程不手改账本、不写本机路径、不靠改 Codist 源码补洞。

## 10. HP-10：小白体验放在最后

核心机制稳定后再做：

- `codist inbox`：只读汇总真实待决策事项；只推送三类卡——需求确认、架构阶段确认、验收；每卡给背景、推荐、不决定的后果、一条可复制命令。机械错误直接给 fix，不造决策卡。
- `fastlane@1` 按现行 REQ-183 保持**简易需求修订**语义：同里程碑最多 3 REQ、有到期、讨论锚点回指、三透镜评审、不写 PRD/ARCH。若要“≤2 文件/≤40 行代码快车道”，必须另立 REQ/AC 与 scope kind，不能偷换现有 fastlane。
- `autopilot` / `interview`：自动编排设计与施工，但三个确认节点不能省。
- `DASHBOARD.html`：可选可视化，不是架构意识的替代品；罗盘和机械门未上线前不做。

**验收**：小白用户不需要理解哈希、回执和账本 seq，也能完成三个关键决策；系统仍保持 fail-closed。

## 11. 对原 FIX-01 ~ FIX-28 的归并

| 原条目 | 本方案处置 |
|---|---|
| FIX-01 恢复链 | **纳入 HP-01** |
| FIX-02 impact floor | **纳入 HP-01/05**，用机器推导补齐，不手改下限 |
| FIX-03 评审债/历史收口 | **纳入 HP-04** |
| FIX-04 submit 超限 | **降级**；当前 WIP 已有额度，先 HP-03 反规避，再触达式拆分 |
| FIX-05 portability/卫生 | **纳入 HP-05**；113 处泄漏逐条分类，不能一刀切删历史 |
| FIX-06 仓库状态/历史快照 | **拆分**：生成物纳入 HP-04；授权/追认/ orphan 图走操作员裁决 |
| FIX-07 M10/时区 | **纳入 HP-05** |
| FIX-08 cases/豁免/教学债 | **保留待验证**；先复现再立小包，不与 T01 混修 |
| FIX-09 账本单读面 | **部分已修**；只补测试，Reader 归位另立小包 |
| FIX-10 POSIX 评审桥 | **F-02/F-12 当前 WIP 已修**；POSIX 探针/路由先复现，必要时并入 HP-02，不照旧审计直接重修 |
| FIX-11 安装/跨平台 | **P1 后备**；先修真实阻塞，不做自研构建后端除非离线安装确实失败 |
| FIX-12 能力基线 | **P1 后备**；补真实 REQ/AC 认领，不直接刷哈希 |
| FIX-13 CLI/错误/测试回归 | **按失败立包**，不做全仓错误码大改 |
| FIX-14 exec/monkeypatch | **纳入 HP-02，P0** |
| FIX-15 Reader/单读面 | **部分纳入 HP-02/03**；避免与 T01 写集冲突 |
| FIX-16 domain I/O 全量重构 | **暂缓**；只修本轮触达边界，不做 8 模块一次性上移 |
| FIX-17 分号/巨石全清 | **改为 HP-03 的增量棘轮**；明确不做全仓 0 分号 |
| FIX-18 时钟/契约债 | **P1 后备**；先防新增，到期债逐条转正 |
| FIX-19 外部解耦 | **纳入 HP-09** |
| FIX-20 claims | **纳入 HP-05**；删除“@1 strict 拒绝”错误前提 |
| FIX-21 文档评审冷启动 | **纳入 HP-09** |
| FIX-22 focus/bootstrap/prd_revision | **待复现**；只修可复现项 |
| FIX-23 CLI 入口/错误码 | **P1 后备**；先补 `--root` 等真实阻塞 |
| FIX-24 架构罗盘 | **纳入 HP-06，P1 核心**；先补 REQ/AC 或修订 AC-186，不塞进 T01 |
| FIX-25 多语言 AST/克隆门 | **暂缓**；第一版只做 Python 反规避与复用索引 |
| FIX-26 契约桩/依赖锥 | **只做依赖锥 HP-08**；契约桩生成暂缓 |
| FIX-27 autopilot/interview | **纳入 HP-10，最后做**；fastlane 保持 REQ-183 需求修订语义，代码快车道另立需求 |
| FIX-28 dashboard | **纳入 HP-10，最后做** |

### 与既有 TODO / 缺口清单的对照

| 既有条目 | 覆盖方式 |
|---|---|
| `docs/M10-BACKLOG.md` C：棘轮摩擦 | HP-03；采用增量语义指标，不做全仓拆分 |
| `docs/M10-BACKLOG.md` D7/D12：TEMP 与证据失真 | **不纳入首批**；先复现并另立小包，避免与 HP-05 的纯逻辑止血混修 |
| `docs/M10-BACKLOG.md` L：wiring 手写元数据 | HP-08 的机器绑定思路；先依赖锥，后 wiring 派生 |
| `docs/M2-INPUT-GAPS.md` G-17/G-18：系统级架构与现状证据 | HP-06 罗盘 + HP-07 角色纠正 |
| `docs/M2-EXECUTABILITY-DESIGN.md` S2/S3/S6：顺序、符号、依赖自证 | HP-08 影响锥；契约桩暂缓 |
| `docs/TODO.md` 当前 T01 写链/恢复问题 | 不在本方案恢复；HP-01 只重放可独立验证的恢复链 |
| 原方案 Wave 4/5 | 拆成 HP-06/07/08/10；罗盘和角色纠正先于 autopilot/dashboard |

## 12. 分阶段退出条件

### 阶段 0：冻结与复原（不写生产代码）

- 记录当前 WIP 文件清单与已验证修复，不 stash、不 reset、不 clean。
- 从 `2246982d` 建干净 hotfix 分支。
- 重跑本方案列出的基线探针，确认哪些仍红、哪些已被 WIP 修复。

### 阶段 1：止血（HP-01 ~ HP-05）

退出条件：

- 干净 clone 的督导、arch、impact、ledger 冒烟通过。
- 无动态执行/猴子补丁；反规避测试通过。
- 评审债不刷屏；历史收口不被后续新图连坐。
- M10、claims、portability 探针全部通过。
- 未提交 PRD/ARCH 语义变更，未重写历史，未合并整个 WIP。

### 阶段 2：全局意识（HP-06 ~ HP-08）

退出条件：

- 每个代码 worker 的 preview 与实际 prompt 都含确定性罗盘。
- architecture facts 与 prescreen 能拦禁止层 import、不存在符号和 arity 错。
- 代码 task 不再要求形式化架构审查报告。
- 影响测试锥能选中真实回归测试。
- 普通任务与架构变更任务走不同评审路径。

### 阶段 3：外部与小白（HP-09 ~ HP-10）

退出条件：

- 空项目 E2E 不手改账本、不写本机路径。
- 小白能用三张决策卡完成需求、架构、验收确认。
- dashboard/autopilot 只在核心门禁稳定后启用。

## 13. 验收命令与测试清单

每个阶段都在**干净 clone**与当前受控工作树各跑一次，记录真实输出，不写“预计通过”。

```text
{python} -m codist.supervisor --help
{python} -m codist.arch check arch/ARCH-0001.md
{python} -m codist.impact check --root .
{python} -m codist.review_debt check --root .
{python} -m codist.prd_revision scan --root .
{python} -m codist.grant --root . list
{python} -m codist.closure check --milestone M1 --now <aware-iso>
{python} -m codist.closure check --milestone M10B --now <aware-iso>
{python} -m unittest discover
```

portability 必须扫描真实 tracked 文件集，不能对 `git archive` 空工作树假跑：

```text
git ls-files > .tmp/tracked-files.txt
{python} -m codist.portability check --all --paths-from .tmp/tracked-files.txt
```

新增必须覆盖的测试：

- `exec/eval`、monkey-patch、分号压行的反例测试；
- 棘轮“存量不变、新增/恶化才阻断”的配对测试；
- 评审债按图去重、历史收口隔离测试；
- M10 数值里程碑、跨时区日历日测试；
- claims 单元素列表/多目标/非字符串测试；
- portability 坏编码继续扫描测试；
- 罗盘金样、6 KiB 预算、排序、哈希绑定、source 漂移、preview/custom/adhoc 一致性测试；
- architecture prescreen 的禁止层、符号存在、arity、重复 API 变异测试；
- fastlane@1 需求修订语义回归，确保没有 ≤2 文件/≤40 行代码绕过门；
- 影响锥变异测试；
- 空项目 Python E2E。

## 14. 明确不做

- 不按原方案一次性执行 28 项、6 Wave。
- 不全仓格式化、不追求“0 分号”、不把千行模块一次性全拆。
- 不做无 allowlist 的全局 `exec/eval` 或 `setattr/sys.modules` 禁令；只精准封堵业务/评审路径的动态执行与运行期替换，隔离执行器例外必须有审计测试。
- 不做多语言 AST 扫描器、跨模块克隆检测、自研构建后端等外围工程先于核心止血。
- 不删除历史授权、评审报告、账本事件或候选文件来求绿。
- 不修改 PRD/ARCH/图纸机器块来绕过门禁。
- 不把当前 WIP 整体合入公共主干。
- 不在本方案中恢复 DRW-0064/T01 或启动 M10B/M10C 新任务。
- 不用 dashboard/autopilot 代替架构罗盘和机械检查。

## 15. 一句话执行建议

**先做 HP-01 ~ HP-05，让主干和门禁重新可信；然后只做 HP-06 架构罗盘和 HP-07 角色纠正。** 这两步最直接兑现“让 AI 每次写代码都有项目全局意识”，同时避免用更多形式主义、更多行数和更多门禁把项目继续推偏。
