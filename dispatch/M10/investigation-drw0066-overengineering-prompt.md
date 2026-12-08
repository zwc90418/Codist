# DRW-0066 与 V3 多轮修复独立调查题面

角色：独立只读调查 worker。模型固定 agy `gemini-4-carbon-high` / high。你只调查，不修代码、不改图纸、不改账本、不写 Git、不运行测试套件、不启动评审/干跑/注册/派工。唯一允许写入是最终报告 `dispatch/M10/investigation-drw0066-overengineering.md`；若工具无法写盘，就在最终答复正文中给出完整报告。

## 背景与操作员问题

操作员原话：「当前不干净的工作区主要是 0066 的图纸问题是吗？你 20 几轮的修复主要是不是过度工程问题还是每次都真有缺陷？你现在启动一个 agy carbon 调查，看看是不是过度工程问题，还是有真缺陷你的修复方向一直偏？」

当前只读事实：
- 分支 `remediation-v3-drw0065-legalization`，HEAD `7b47672d2716c5dbdc1c7efa8d16d7e01ab04624`，本地/远端同名分支落后 4 个提交。
- `origin/main` 与本地 `main` 为 `edf9dd088ea935b9ec1a4dcf5e2c479d08e4a1d0`。
- `git status --porcelain=v1`：58 个已跟踪文件标记修改，134 个未跟踪状态项（含目录），暂存区 0 文件。50 个文件有实际 diff；8 个文件内容哈希与 HEAD 相同，仅 Git 状态元数据未刷新。
- DRW-0066 候选 `drawings/DRW-0066.md` 与 `dispatch/DRW-0066/rev1-candidate.md` 是未签字候选；生成器 `run/tools/build-drw0064-rev4-candidate.py` 比候选更新，候选尚未重建。
- 已批准的一次性 early-handover 例外只写了授权文档和检查逻辑，**官方 `operator.override` 尚未追加**；本轮不得追加。
- DRW-0066 计划拆 T11→T12→T13→T14 四个串行任务，新增/准备新增 `src/codist/review_docs.py`、`src/codist/supervisor_lineage.py`、`scripts/drw0066_preflight.py` 及两份测试。
- DRW-0065 的正式状态记录包含第 1–23 轮干跑/评审/合法化修复；DRW-0064/T01 又经历多轮修复与最终 r2 fail。操作员说的“二十几轮”主要覆盖这条 V3 链，不要只盯着 DRW-0066 一个文件。

## 调查目标

请直接回答：**这二十多轮里，哪些是真缺陷，哪些是过度工程/流程自造问题？修复方向是否已经偏离？当前脏工作区是否主要由 DRW-0066 图纸造成？**

## 必读证据（按此顺序，先事实后判断）

1. `dispatch/M10/defect-log.md` 全文，尤其 A/B/C 三组。
2. `dispatch/M10/REMEDIATION-V3/status.md` 全文，重点第 1–23 轮、PR #3/4、DRW-0064/T01 与最终止损。
3. `dispatch/DRW-0064/plan-b-design.md`。
4. `dispatch/DRW-0066/dry-run.md`、`dispatch/DRW-0066/formal-review-history.json`、`dispatch/DRW-0066/T11-baseline-manifest.json`、`dispatch/DRW-0066/T11-baseline-equivalence.json`、`dispatch/DRW-0066/T11-full-ledger/manifest.json`。
5. `run/drw0066-review-debug.json` 及其中指向的 `reviews/attempts/**`、`reviews/evidence/**` 关键文件；用 glob 找 DRW-0066/DRW-0064/T01 的正式 review 报告与 attempt。
6. `reviews/D-923b7e747efe4a8f9fcc3b029af0717d.json`（DRW-0064/T01 最终 r2）及 `dispatch/M10/investigation-t01-repair-recurrence.md`（若存在）。
7. 当前候选 `drawings/DRW-0066.md` 的机器块、写集、预算、门禁与 T11–T14 定义；生成器 `run/tools/build-drw0064-rev4-candidate.py`。
8. 当前 diff 的真实构成：`git status --porcelain=v1`、`git diff --stat`、`git diff --name-only`、`git diff -- src/codist/...`、`git show HEAD:<path>`。不要修改工作区。
9. 关键生产实现：`src/codist/ledger_store.py`、`src/codist/ownership.py`、`src/codist/dispatch.py`、`src/codist/review.py`、`src/codist/review_docs.py`、`src/codist/supervisor_lineage.py`、`src/codist/supervisor_bundle.py`、`src/codist/review_docs.py`、`src/codist/channel_adapter.py`、`scripts/drw0066_preflight.py`。

## 必须回答的问题

### 1. 脏工作区归属

把当前脏改动分成四组，并尽量给出精确路径与数量：
- A：DRW-0066 直接产生的图纸/候选/调查/迁移脚本；
- B：为 DRW-0066 过门禁而改的生产代码与测试；
- C：DRW-0065、M10C 或更早遗留的未提交改动；
- D：账本、run、日志、注册表等运行/生成物。

回答：**图纸文件本身是不是脏工作区的主要部分？如果不是，主要面积在哪里？**

### 2. 二十多轮逐类定性

不要机械地给每轮写长篇传记。按“同一根因族”归并，但必须覆盖：
- DRW-0065 官方干跑第 1–23 轮；
- DRW-0065 PRD 合法化/首钉/作者链/Carbon 传输修复；
- PR #3/4 云端 review 与后续修复；
- DRW-0064/T01 多轮修复及最终 r2；
- DRW-0066 候选、干跑、评审与迁移修复。

对每个根因族给出表格列：
`轮次/报告 | 原始 finding | 分类 | 证据 file:line/seq | 是真缺陷还是过度工程 | 最小修法 | 当前处置是否过头`

分类只用：
- `REAL_PRODUCT_DEFECT`：真实生产行为错误；
- `REAL_TOOLING_DEFECT`：通道、沙箱、超时、适配器、锁、恢复等真实工具缺陷；
- `FIXTURE_OR_BASELINE_DEBT`：旧测试/旧基线/历史债；
- `REVIEW_OVERREACH`：reviewer 误报、越权、把建议当门禁；
- `OVERENGINEERING`：为自证/仪式/新机制而新增的无直接用户价值复杂度；
- `PROCESS_FAILURE`：止损、调查、变更冻结、验收范围等流程失败。

必须明确：**有没有“每轮都是真缺陷”的情况？如果有，指出哪些；如果不是，指出从第几轮开始主要问题变成过度工程或流程失败。**

### 3. 非收敛根因

找出 3–5 个主根因，解释“为什么修一轮就冒新 finding”。重点核查但不限于：
- 候选哈希、作者日志、材料清单、评审 binding 是否形成自引用/移动靶；
- 是否把 reviewer 对证据仪式的偏好当成无限扩张的产品需求；
- 是否用新增模块/新图/新 override 解决本可局部修复的问题；
- 是否让 DRW-0066 承担过多迁移、恢复、谱系、评审、关图职责；
- 是否在根因未清时连续触发多轮修复，违反两轮止损；
- 真实缺陷是否被过度工程修复掩盖或扩大。

### 4. 修复方向审计

逐项判断下列对象是“必要且范围合理”“必要但实现过度”“不必要/应删或降级”：
- DRW-0066 四任务拆分；
- `review_docs.py` 与 `supervisor_lineage.py` 两个新生产模块；
- `scripts/drw0066_preflight.py` 及 A→C 迁移；
- early-handover 一次性 override；
- T11 全账本 2090 事件快照、四投影 golden、56 次历史倒序证明；
- 23 轮 DRW-0065 的作者链、材料封存、host binding、Carbon 分块宿主；
- 192 KiB 单内容分片与 wrapper 错误码映射；
- line-limit/ratchet 为迁就实现而压缩代码；
- 新图是否比继续修 DRW-0064 更简单。

给出“应保留 / 应简化 / 应回退 / 应延期”的四清单。不要实际执行回退。

### 5. 真实剩余缺陷与最小路径

列出目前**已证实仍真实存在**的生产/工具缺陷，最多 10 条，按严重度排序。每条给：
- 复现或证据；
- 影响；
- 最小修复边界（文件级，不写补丁）；
- 是否值得继续当前 DRW-0066 路线。

然后回答：**现在应该继续原 DRW-0066/T11–T14，还是先停止并重做一个更小的修复图？** 给 A/B 两案与明确推荐。推荐必须以证据和总成本为依据，不得为了迎合操作员而断言“全是过度工程”。

## 报告结构

1. 结论（≤12 行，直接回答操作员）
2. 脏工作区归属表
3. 二十多轮根因族分类表
4. 非收敛的 3–5 个根因
5. 修复方向审计（保留/简化/回退/延期）
6. 真实剩余缺陷（≤10）
7. A/B 方案与推荐
8. 未决与需要操作员决定的事项
9. 证据索引（file:line / ledger seq / report path）

## 纪律

- 所有结论必须给证据；推断标“高概率推断”，无法证实的标“待验证”。
- 不许把“测试通过”当设计合理，也不许把“reviewer 提了 P1”自动当真实缺陷。
- 不许建议放宽安全/并发/账本不变量的门禁来求绿；过度工程的修法是删除冗余机制，不是削弱真实不变量。
- 只读。不要运行会写盘的测试、dry-run、review、register、dispatch、supervisor。
- 最终报告用中文，结论先行；报告文件本身是唯一允许写入路径。
