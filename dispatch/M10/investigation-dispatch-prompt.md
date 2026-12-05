# 独立调查：常驻督导为什么没承担派工（四层原因）

你是独立调查员（codex `gpt-6.2-astra`，effort high，只读）。工作区 `F:\codist`。

## 约束（硬）

1. **只读**：不许改 `src/**`、`tests/**`、`ledger/**`、`arch/**`、`prd/**`、`drawings/**`、`reviews/**`、`docs/**`、`.codist/**`，不许写账本、不许提交 Git、不许开宿主 Goal。
2. 只准跑**只读**命令：`rg`、`git log/show/diff --stat`、`py -X utf8 -m codist.next`、`codist.ledger verify --full`、读 `run/supervisor/*.json`。**不要**跑 `codist.supervisor run`、`dispatch`、`closure`、测试套件（会挂死）。
3. 每个结论必须给**文件:行**或**命令 + 原始输出**。区分"我跑过"和"我读代码推断"。
4. 唯一允许写的文件：`dispatch/M10/investigation-dispatch-r1.md`（你的报告）。

## 待查的四层原因（按现场记录）

**第一层：派工前的受保护路径扫描把派工拒了（D7/D12）。**
`src/codist/worker.py` 的 `_protected()` 曾用 `os.walk` 扫全仓，把 ACL 不可读的 **codex 沙箱临时目录**记成错误 → 上层映射 `BLOCK_WORKER_DENYLIST` 直接拒派。01:38 的修复只忽略"仓库顶层 `run/` 之下"的 `OSError`。要查：
- 修复后 `run/` 之外（例如 `dispatch/**/channel-*/`、`%TEMP%\codex-*`）还会不会重现同类死锁？
- 这条修复有没有把真正的越权读也一起放过（fail-open 风险）？
- 现在是"每次 codex 运行都可能留下不可读目录"，是否该由派工器在启动前**自动设置仓外 TEMP**（预检里已有这个想法）？预检代码在哪、有没有真接上？

**第二层：code 任务的自评审必然失败（`code_bundle` 无调用方）。**
`src/codist/code_bundle.py:118 build_bundle` 在 `src/`、`scripts/` 零调用方，而 `src/codist/review_channel.py`（约 970 行附近）的宿主评审要求 `dispatch/<DRW>/<T>/code-bundle.json`，结果每次自评审都是 `E_FIELD_MISSING / input_incomplete`。要查：
- 唯一链路：谁该生成它？`worker.py`、`codist.dispatch`、宿主评审三段里哪一段缺了这一环？
- 为什么 01:44 那次派工到了 `propose_pending` 之后才暴露，而不是派工前就报错？
- 修法应落在哪：派工前生成（并纳入派工产物）、还是评审前按需生成？给出**最小且不重复造轮**的方案与落点文件:行。

**第三层：`propose_pending` 重放把督导 tick 停住。**
01:44 的记录：worker 落 `propose_pending` 后，督导不再推进。要查：
- `propose_pending` 在哪个模块产生、由谁消费（`src/codist/supervisor*.py`、`dispatch.py`、`worker_runtime.py`）；
- tick 的哪一步因为 `propose_pending` 变成空转（是 gate 不认它、还是 route 计算把它当阻塞）；
- 这是**设计上的等待人来裁决**，还是**状态机漏了一个自动动作**？如果设计如此，那么"无人值守"这一模式下缺的是哪条显式裁决入口（谁写、写什么事件、边界是什么）。

**第四层：没有"按（图纸 + 任务）重派"的入口（D11）。**
`codist.supervisor queue add` 只接**图纸 id**；任务级的派工由 `codist.next` 推断，而 `codist.next` 把"上一任务未受理"当阻塞。要查：
- `codist.next` 的 route 计算（哪个函数、哪些阻塞条件）与 `supervisor` 的 dispatch 步骤如何耦合；
- 若要加"重派指定任务"，最小改动面是什么（新队列字段？新 CLI 子命令？事件类型？），会不会与"一个事实一个权威"冲突；
- 这套改动是否**需要 PRD 层的新 REQ/AC** 才能登记（即：现有 REQ 里有没有一条覆盖"派工器可重派指定任务"；没有的话，是新增 REQ 还是扩展既有 REQ 的 AC）。给出明确判断与理由——操作员已授权"如确有必要可以升 PRD"。

## 另外两条也请一并核实（它们会让督导一启动就停）

- **图纸 amend 后 active pin 不匹配**：`E_SUPERVISOR_WAKE_INVALID: active drawing does not match the verified next route` 在什么条件下触发？`drawing.activated` 与 `task.activated` 的先后/hash 校验在哪一步？这是设计（必须先激活）还是缺陷？
- **`run/supervisor/budget.json` 的 BOM 崩溃**：`run/supervisor/last-run.err` 记录过 `corrupt budget.json: Unexpected UTF-8 BOM`，而 `run/supervisor/budget.backup-20261130T014516.json` 存在。要查：谁写它、为什么写到一半会带 BOM、`_load` 只接严格 UTF-8 是否该容忍 BOM（还是写入侧必须保证无 BOM）。给出取舍理由。

## 交付

`dispatch/M10/investigation-dispatch-r1.md`，结构固定：

1. **一句话结论**：四层原因里哪几条是真缺陷、哪几条是设计如此。
2. **逐层**：现象 → 根因（文件:行）→ 证据（命令/输出/代码引用）→ 最小修法（落到具体函数与新增/修改的符号）。
3. **是否要升 PRD**：明确 yes/no；yes 的话给出要新增/修改的 REQ/AC 文本草案（含验收判据），并说明为什么不能只靠实现修复。
4. **施工顺序**：哪几条必须先修（阻塞关系）、哪几条可以并行；每条给出可复核的验收命令。
5. **不要做的**：明确列出你判断"看起来像修法但其实会放宽判据"的选项（例如关 TLS 校验、扩大路径白名单、把 `propose_pending` 当成功）。

报告要能被督导直接拿去派工，别写"建议进一步调研"这类空话。
