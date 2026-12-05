# codist 独立审查：门禁通过之后仍然断链

结论：**不通过。确认 8 项工具问题：7 项 P1、1 项 P2。** 其中 C04 是旧 TODO 已提到的 plan 漂移问题的进一步根因定位，不能冒充完全新发现；其余 7 项未见于 brief 的 K1–K6、run1 报告列举项或 run2 的 11 组评审问题。这里的“新”只相对于实际查阅的记录，不声称穷尽开发者的所有历史讨论。

审查日期：2026-11-08。以 `<tool-repo>\src\codist` 当前源码为判定对象，以 run2 原件为输入，未采信作者的“授权／已核对／合规”文字作为通过证据。独立逐字节比较：86 个 Python 文件中，当前源码与 run2 工具副本仅 `dsh_bridge.py`、`host_selfcheck.py` 不同；本报告涉及的缺陷文件相同。run1 与 run2 的 27 份需求讨论逐字节一致。哈希收据见 `audit-manifest.json`。

未写原仓库、实验目录、归档、任何账本或会话。没有调用实验的 `codist.cmd`，因为它会写 `run/gates.log`。没有运行会创建账本锁文件的原始注册命令。除本目录的 PRD 反例文件外，变异均在内存中；涉及注册的探针用内存替换最终持久化，并明确区分“某一道门放行”与“完整注册成功”。

复核命令：本环境 `py -3` 返回 `No installed Python found!`，因此使用已实际找到的同一 Python 3.12 解释器；这个环境现象不计作工具缺陷。

```powershell
$env:PYTHONPATH='<tool-repo>\src'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONIOENCODING='utf-8'
$AuditPython='<python>'
& $AuditPython -B .\audit-probes.py
```

全部探针、原始结果分别在 `audit-probes.py`、`audit-evidence.json`。下列输出摘录均来自本次复核，不是实验产物里的自证。直接运行原件的 `drawing check ... --root <sandbox> --stage list` 确实退出 0、输出 `pass`；在实验目录直接运行 `python -B -m codist next --json` 确实建议派工 `DRW-0001/T01`。

### C01 PRD 升版后仍无法按提示重签，修订流程走进死路   [P1] 置信度=高

- 证据：`<sandbox>\plugins\codist\skills\codist-flow\SKILL.md:64` 指导内容修改后用 `prd confirm` 重签，`:70` 要求已注册内容先升版。`<tool-repo>\src\codist\prd_registration.py:74` 只要旧 confirmation 存在且摘要不等，就在 `:86` 无条件抛 `ConfirmationMismatch`，没有“已经升 revision”的分支；`:27` 却提示“先升 revision 再确认”。探针 `confirmation` 将原件复制到本目录，**已改为 rev2 且修改一条需求**，结果仍为 `ConfirmationMismatch`、`unchanged:true`，错误继续要求“先升 revision”。摘要本身不包含 revision，见 `<tool-repo>\src\codist\canonical.py:45`。
- 为什么挡“能用”：run2 刚被评审驳回，作者下一步就要改 PRD；照 skill 升版再 confirm 也无法修复旧摘要，只能自己发现还要处理旧 confirmation。这不是 run1 的“没有 confirm 命令”，而是新增命令不能完成它宣称的重签流程；不读实现的用户会重复撞同一码。
- 修法方向：明确区分已有版本重放与新版本待确认，提供有授权语义的重签路径，并让错误提示准确指出实际缺失步骤。

### C02 锚点单调基线没有接入 PRD 注册门，删除历史需求仍能过覆盖检查   [P1] 置信度=高

- 证据：`<tool-repo>\src\codist\prd.py:279` 的新版本注册只调用 `gate_findings`；`<tool-repo>\src\codist\sources_model.py:459` 至函数结束只做当前锚点判定、双向引用和可选 claims 检查，没有读历史 baseline。真正拒绝锚点消失的是 `<tool-repo>\src\codist\sources.py:95`，它没有接入上述调用链。探针 `source_baseline` 从内存副本删除原来判为 prd 的 `codist/2026-10-21-decisions#02`，同步移除 coverage 与 source_refs，保留该 REQ 的其他合法来源：单独基线检查返回 `E_ANCHOR_MISSING`，**注册实际使用的覆盖门返回 `[]`**。
- 为什么挡“能用”：整理旧讨论、漏拷文件或修订 PRD 时，一次漏跑独立 sources 命令就能让注册口接受已经丢失的历史输入；注册成功没有兑现“需求覆盖是注册硬门”的承诺。本探针证明覆盖门失守，没有借此向真实账本注册新版本，也不把覆盖门通过冒称所有其他门通过。
- 修法方向：让独立 sources 检查与 PRD 注册调用同一个包含历史单调性与基线存在性的覆盖判据。

### C03 里程碑确认只核对 PRD 工作稿，未注册的同版改稿也能通过上游门   [P1] 置信度=高

- 证据：`<tool-repo>\src\codist\milestones.py:498` 读取 PRD Markdown；`:408` 的 `check` 只把计划 pin 与该工作稿的 id/rev/重算 hash 对比，未对照 PRD 注册事件或注册快照。`:326` 的 `arch_gate` 核对 ARCH 后，将 PRD 的 **id/rev** 交给影响面门，未比较 ARCH 所钉的 PRD hash 与当前计划的 PRD hash。探针 `milestone_prd` 保留 PRD rev1，修改一条 statement，并把计划 pin.hash 改为工作稿新 hash：原注册 hash 为 `99833b67…`，新 hash 为 `4a0ff764…`，`check(registering=True)` 与真实 `arch_gate` **均返回 `[]`**；账本与 ARCH 原 pin 完全未动。
- 为什么挡“能用”：用户先改 PRD 再划里程碑时，工具会把未确认、未注册的内容当作上游事实，即使同版内容已与合法 ARCH 的依据矛盾。这项是上游真实性检查缺失，补一份真实的里程碑评审也不能使那份 PRD 工作稿变成已注册版本；探针没有调用真实 confirm，也没有声称评审门已通过。
- 修法方向：确认时从可信 PRD 注册事实取内容，交叉核对计划、PRD 与 ARCH 三者的完整版本 pin，拒绝工作稿替代已注册上游。

### C04 里程碑确认事件没有保存合同，未确认的 plan 改动直接改变派生与范围门   [P1] 置信度=高

- 证据：`<tool-repo>\src\codist\milestones.py:593` 的事件 payload 仅记录 PRD id/rev、ARCH pin、条数和规模摘要；没有计划内容 hash、不可变快照引用、REQ 归属或依赖边。`:606` 先追加事件，`:615` 随后直接覆盖 `plan.milestones.json`。读取侧 `<tool-repo>\src\codist\next.py:229`、`:317` 直接信任该文件；`<tool-repo>\src\codist\prd_revision.py:462` 也直接拿其中映射判范围。探针 `plan_authority` 的两个独立内存变异均不改事件：① 仅交换 plan 中 M1/M2 数组位置，`next` 从 M1 改为建议“写 M2 的第一张图纸”，未报确认漂移；② 把 `REQ-01` 的归属由 M2 改为 M1，针对同一候选图的里程碑门从 `E_TRACE_OUT_OF_SCOPE` 变成 `[]`。
- 为什么挡“能用”：落盘计划成为账本之外的另一份权威；合并冲突、写入中断或意外改动会改变施工范围，而且只靠事件无法恢复当时到底确认了什么。旧 `<tool-repo>\docs\M2-INPUT-GAPS.md:58` 已记录“milestones check 只校验草稿／plan 漂移无人检查”；本次新增定位是**确认提交本身没有足够内容供恢复和核验，且真实下游门会因此翻转**，不把旧症状重复计为全新发现。
- 修法方向：确认提交绑定可恢复的完整计划与内容摘要，下游消费前核实其对应确认事实，缓存丢失或漂移走明确的重建流程。

### C05 任意项目的 DRW-0003 都继承 codist 自举特权，可跳过 M1 收口门   [P1] 置信度=高

- 证据：`<tool-repo>\src\codist\prd_revision.py:49` 硬编码 `BOOTSTRAP = {"DRW-0003": "DEC-10"}`，`:50` 固定 M1；`:544` 的豁免只看图号和未完成前置集合，没有核对项目身份、DEC-10 授权事件或能力来源。探针 `bootstrap` 使用 run2 的真实计划与空收口集合，让候选图位于 M2：`DRW-0002` 和 `DRW-0004` 都报 `E_MILESTONE_NOT_READY`，只改图号为 `DRW-0003` 后该错误消失。其余范围错误在原始结果中全部保留，**不宣称整张图已通过**。
- 为什么挡“能用”：普通项目按自然编号写到第三张图，会获得仅为 codist 收口器准备的特权；它无需获得本项目的越级施工授权。旧文档提过 codist 自举例外，但这个判据实际作用于所有项目，是工具边界泄漏。
- 修法方向：撤销全局图号特例，确需自举时只接受绑定项目、对象、能力与有效期的可核验例外。

### C06 next 把“非终态”当“可派工”，会重派阻塞和评审中的任务   [P1] 置信度=高

- 证据：`<tool-repo>\src\codist\next.py:467` 的默认选择器只排除 accepted/skipped，未排除 current、blocked、completed、reviewing；`<tool-repo>\src\codist\next_model.py:94` 的 preflight 实现重复同一判据。探针 `next_states` 对两任务依赖链逐态输入：T01 为上述四种状态时，两种 next 都建议“派工 DRW-9000/T01”；T01 为 skipped 时都建议派 T02，但同工具 `<tool-repo>\src\codist\flow_model.py` 的 `dependency_gate` 返回 `pending`，只有 accepted 才返回 ready。
- 为什么挡“能用”：用户依赖 skill 推荐的“唯一下一步”时，会在任务等待解锁或评审时再次派工；跳过、替代任务的后续依赖也不能靠把 skipped 当 accepted 处理。这里证明的是指导与领域状态机冲突，不声称 next 自己写账本，也不声称已绕过真实派工入口的所有其他保护。
- 修法方向：由同一个任务状态与依赖判据生成下一步，区分可领取、在途、待评审、阻塞和跳过后的依赖改指。

### C07 ARCH 注册事务不覆盖判重与快照，并发确认可破坏已提交历史   [P1] 置信度=高

- 证据：`<tool-repo>\src\codist\arch_register.py:104` 在锁外读取同版本事件，`:139` 写同名快照，到 `:156` 才调用 ledger.append；`<tool-repo>\src\codist\arch_snapshot.py` 的 `write_snapshot` 明确覆盖已有不同字节。`<tool-repo>\src\codist\ledger_store.py:321` 起仅在 append 内加锁，校验 payload 形状后直接追加，不重新核对 ARCH 版本唯一性。探针 `arch_race` 用两份内容 hash 相同、合法确认时间不同的输入，同步停在判重后再推进两个真实 `register_file`：两者均 `ok:true, already:false`，内存账本产生 **2 条**事件；同一个最终快照让真实 `verify_payload` 对其中一条报 **`E_ARCH_SNAPSHOT_HASH`**。
- 为什么挡“能用”：两个会话同时注册或重试同一架构时，即使没有人改业务设计，仍可能让已成功注册的事件失去匹配快照，随后重建索引失败。这是可确定构造的竞争窗口；本次用内存持久层交错复现，未向原账本写入，也未进行真实跨进程压测。
- 修法方向：把版本判重、快照不可变性和事件提交纳入同一并发控制边界，重试必须复用已提交的相同事实。

### C08 skill 宣称 full 真跑证据，实际通过只到静态校验与注册   [P2] 置信度=高

- 证据：`<sandbox>\plugins\codist\skills\codist-flow\SKILL.md:135` 明写“full 会跑证据命令并通过后才落产物”。实际 `<tool-repo>\src\codist\drawing.py:909` 调用静态 `validate_machine`，`:937` 做注册检查，`:947` 进入提交；`:734` 显示 full 相对 list 的校验增量含 confirmation，并没有执行任务命令。探针 `full_check` 保留真实全文校验，只替换写锁与最终 `_commit`，同时安装禁止启动子进程的审计钩子：结果 `findings:[]`、到达 `would_commit`，而原实验目录 **tests 不存在**，也没有触发任何执行尝试。
- 为什么挡“能用”：只读 skill 的用户会把“已注册”误读为“证据已经跑过”，无法准确判断交付物距离可施工还有多远。这是工具使用合同的错误，不是把设计阶段没有未来实现或测试本身判成缺陷，也不是 K6 的独立评审缺失。
- 修法方向：准确说明静态校验、签署注册和实际执行各自证明什么，并在输出中清楚标明证据是否真正执行过。

**需求记录本身的缺口，单列、不计入以上工具问题。** 本次独立扫描 27 份讨论，未找到“标准库”“standard library”“stdlib”约束；更直接的反证是 `<sandbox>\reqdiscuss\codist\DRAWING.draft.md:544`、`:558` 等处本来就以 `{python} -m pytest` 作例子。因此不能把冷启动作者选第三方依赖归罪于它漏读了“只能标准库”。如果这是产品硬约束，应补入需求讨论并完成正式覆盖，而不是拿工具自身当前技术栈倒推项目需求。K4 的 pytest 门禁问题已有明确编号，本报告不重复计数。上一轮的前向验收依赖、CLI 生产者缺失等图纸问题也不重新包装成新工具发现。

**如果不修，最先崩的是哪一步。** 从 run2 当前“评审不通过”的实际状态继续，最先可确定撞墙的是 **修订 PRD → 升版 → 按 skill 执行 `prd confirm`**：C01 会再次拒绝，且给出已经执行过的修复建议。即使作者靠读源码绕开，C02/C03 仍可能让删失的历史需求和未注册 PRD 工作稿进入下一阶段，C04/C05 还能让范围和前置门与确认事实分离；进入施工后，C06 又不能提供可信的下一步。四件制品已注册，只证明走过了当前这些门，不能作为“这条链能用”的收据。
