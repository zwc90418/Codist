# A5b 只读评审任务：DRW-0014 收据补记 + 债务/待办对账

你是**只读评审**（不是施工）。仓库 `F:\codist`，分支 `main`，HEAD 应为 `8b05603`
（A5b 任务书提交；其父 `16d479b` 是 M4 A3 的实现提交）。工作树里只应多出本轮 A5b 的
新增/修改文件（`git status --porcelain` 见下）。**不得修改任何文件**，只输出结论。

## 0 背景（判定需要的上下文）

- M4 收口时由 A6 直接产出 `docs/closure/M4.json`（59 条证据），**A5（任务收据）没有派工**。
- `drawings/DRW-0014.md`（rev1，注册 `drawing.validated` seq **173**；M4 收口 `milestone.closed`
  seq **174**）的 8 个任务都在 `declarations.created` 里声明了
  `dispatch/DRW-0014/T0x/receipt.md`，这 8 个文件**此前一直不存在**。
- 本轮 A5b 做两件事：(1) **post-hoc 补记**这 8 份收据——统一标注“A5 补记（post-hoc，2026-11-06）”，
  只写 M4 收口后复跑实测的命令/退出码/输出 hash/时间；(2) 三处债务/待办对账。
- **允许写**：`dispatch/DRW-0014/T01…T08/receipt.md`（8 份新建）、`dispatch/M4/A5/**`、
  `reviews/REVIEW-DEBT.json`（+1 条，`updated_at` 改当天）、`docs/TODO.md`（只 §1 三处 + pre-M4
  表 227/228 两行）。
- **禁止写**：真实账本（应保持 **174** 条事件）、`drawings/**`、`prd/**`、`arch/**`、
  `docs/plan.milestones.json`、`reviews/*.placeholder.json`、Git 提交。

## 1 你要审的文件

| # | 文件 | 说明 |
|---|---|---|
| 1 | `dispatch/DRW-0014/T01/receipt.md` … `T08/receipt.md` | 8 份收据，共 42 条 task evidence |
| 2 | `dispatch/M4/A5/logs/T01.log` … `T08.log` | 每任务原始复跑记录（命令、exit、原始 hash、工作树前后） |
| 3 | `dispatch/M4/A5/logs/gates.log` | 13 张图纸 `--stage list` + 本图 `--stage full` |
| 4 | `dispatch/M4/A5/logs/summary.json` | 机器可读的复跑汇总（42 条记录） |
| 5 | `dispatch/M4/A5/rerun_evidence.py` / `build_receipts.py` / `check_receipts.py` / `analyze_c14.py` | 复跑、生成、交叉核对与 C-14 分析脚本（数字来源可复核） |
| 6 | `dispatch/M4/A5/logs/c14-*` | C-14 的全量输出捕获与 `c14-normalized-diff.txt` |
| 7 | `reviews/REVIEW-DEBT.json` | 15 → 16 条 |
| 8 | `docs/TODO.md` | 三处对账 |
| 9 | `dispatch/M4/A5/report.md` | 本轮报告（如已存在） |

事实源是 `docs/closure/M4.json` 的 `evidence[]`（`drawing=DRW-0014` 的 **42** 条：T01 5、T02 4、
T03 4、T04 3、T05 4、T06 5、T07 2、T08 15）。

## 2 必查项（逐条给结论）

### 2.1 42 条 evidence 是否全覆盖、有没有凑数/复制粘贴

1. 从 `docs/closure/M4.json` 取 42 条的 `(task, id, cmd, expect_exit, actual_exit, output_sha256)`。
2. 8 份收据的 §1 表格必须**恰好**覆盖这 42 个 `(task, id)`：不能漏、不能多、不能把一条写两遍。
3. 每条的命令原文必须与 closure 的 `cmd` 逐字一致（只允许 `{python}` → `py -3`）。
4. 收据里每条“本次复跑 exit”必须等于 closure 的 `actual_exit` 与 `expect_exit`（本轮应全 0）。
5. 收据里每条“输出 sha256”必须等于该条在 `summary.json` 里的 `output_sha256`，且标注的
   “与 closure 一致/不一致”必须与 `summary.json` 的比较结果一致。
6. **判“是否复制粘贴”的口径**：42 条里有 20 条是 unittest，归一化后 hash 相同是正常现象
   （数字与耗时被抹掉）；要看 `logs/T0x.log` 里每条的 `raw stdout sha256` / `raw stderr sha256`
   是否随命令不同而不同、`duration` 是否合理、`head/tail` 是否是那条命令自己的输出。
   若同一 hash 出现在**不同命令族**（如 unittest 与 CLI 同 hash）却没有解释，记 P1。

### 2.2 复跑是否真的跑了

1. `logs/T0x.log` 必须含：命令原文、argv、expect/closure actual、本次 exit、归一化 hash 对照、
   原始 stdout/stderr sha256 与字节数、`git status before/after`、时间戳（`started_at`）。
2. `summary.json` 的 `records` 必须正好 42 条，`mutated` 必须为 `false`（没有任何命令改动工作树）。
3. 抽查 2–3 条（建议 T01/C-04 `arch rebuild`、T06/C-05 `review_debt check`、T08/C-14 全量），
   亲自跑一遍（只读命令；`unittest discover` 很慢可不跑，但要看日志里的 `Ran 2104 tests … OK`），
   核对 exit 与收据一致。
4. **已知差异，需要你判闭合是否成立**：T08/C-14（全量 `unittest discover`）本次归一化
   `output_sha256=a6d7f5e0…`，closure 记录 `8e79b0ff…`。收据现在的口径（`logs/c14-normalized-diff.txt`）：
   ① 在 `8b4ce6d`（M4 收口提交）的**干净克隆**里复跑 2035 条，exit 0，归一化 hash 与 closure
   **逐字相同**（`8e79b0ff…` / `a7c7311a…`）；② 当前树 2104 条连跑两次 hash 相同
   （`a6d7f5e0…` / `573769d0…`）；③ 两边归一化输出只差 **3 行**，都是“进度点串 + 固定消息”，
   点串分别多 26 / 23 / 20 个点（合计 **+69** = 新增用例数），消息尾巴逐字相同、无 finding 行差异。
   为此前“新增反例打印导致”的说法已撤回。**环境与前后状态**见 `logs/c14-repro-env.txt`
   （`8b4ce6d` 干净克隆、跑前跑后 `git status` 均为空、捕获写在克隆外、Python 3.12.9、
   `PYTHONPATH=<克隆>/src`）。**你判**：这个复现与逐行差异是否真的解释了该 hash
   差异（而不是巧合或口径被调过）。

### 2.3 REVIEW-DEBT 新增条目

1. 条数 15 → 16；`py -3 -m codist.review_debt check` 必须 exit 0。
2. 新条目必须是 `ARCH-0001` rev4：`status="placeholder"`、`owner="supervisor"`、
   `due="2026-12-31"`、`target_milestone="M5"`；`reason` 必须写“rev4 只有占位，正式评审归 M5”。
3. `artifact.hash` 必须等于 `arch/REGISTRY.json` 里 `ARCH-0001` rev4 的 `arch_hash`
   （也等于账本 seq171 的 `payload.arch_hash`，也等于 `reviews/ARCH-0001.rev4.placeholder.json`
   的 `artifact.hash`）；`arch/ARCH-0001.rev4.md` 的 sha256（`snapshot.sha256`）应写在 `reason`
   里而不是冒充 `arch_hash`。若 hash 取错（例如把文件 sha256 当 `arch_hash`），记 P1。
4. 既有 15 条的内容必须**一行不动**。`git diff reviews/REVIEW-DEBT.json` 允许的改动是：
   新增条目块、`updated_at` 一行、以及 `note` 末句——**`note` 是督导明确授权的**：
   `dispatch/M4/A5/fix-round2.md` 第 5 行要求把“注册后由督导补一条债务”改成“债务已补（2026-11-06）”，
   以免 note 与 items 不一致。除这三处外不应有别的变化。
5. `updated_at` 必须是 2026-11-06。

### 2.4 TODO 三处是否只动指定条目、G-2 是否被误标完成

`git diff docs/TODO.md` 应**只有 5 行变化**：

1. 第 107 行“校验器缺两条码”：`- [ ]` → `- [x]`，证据里必须出现
   `drawing_task.py::machine_cmd_verdict`、`run_debt.py`、`tests/test_machine_run_assert.py`、
   `tests/test_run_debt.py`、`drawings/RUN-DEBT.json`、`docs/DRAWING-CODES.md` §8.20、提交 `16d479b`。
   逐条核这些文件/符号是否真实存在。
2. 第 189 行 G-1：`- [ ]` → `- [x]`，写“已由 A2 关闭（2026-11-06）”与
   `arch_snapshot.py`、`arch/ARCH-0001.rev3.md`/`rev4.md` 快照、`arch rebuild`、
   `tests/test_arch_snapshot.py`、账本 seq171。
3. 第 190 行 G-2：**必须仍为 `- [ ]`**；到期从“M4 首图注册前评估”改为“M5 / ARCH rev5 评估”，
   并写清已接线（layers、技术选型/造买）与仍未接（drivers/ADR/棘轮）。若被标成 `[x]`，记 P0。
4. pre-M4 表两行：227 行改“已关闭”，228 行改“M5 / ARCH rev5 评估”。
5. 不允许顺带清其它 M4 到期条目（例如 221 行“校验器缺两条码（machine run 的断言面）”仍按
   原文保留——这是**未授权同步**，本轮不擅自改；若你判它为必须同步的 P1，请明确说“需要督导授权”，
   而不是把它当成施工遗漏）。

### 2.5 边界

**外部并发写入（不是 A5b 产物）**：工作树里有两个文件不是 A5b 创建的——
`dispatch/M4/session_send.py`（自述 “Supervisor-only: send a prompt into an existing DSH session”，
mtime `2026-11-06 20:26:11`）与 `dispatch/M4/A5/fix-round1.md`（督导转达 codex 第 1 轮意见，
mtime `2026-11-06 20:26:09`）。A5b 未创建、未修改它们，也**不会删除别人的文件**
（AGENTS.md：不得覆盖他人改动）。判边界时请把 A5b 产物限定为 §1 列出的文件与 8 份收据；
外部文件可以如实记为“需督导核定归属”，但不要算作 A5b 越界。

1. `git status --porcelain` 中属于 A5b 的应只有：8 份 `dispatch/DRW-0014/T0x/receipt.md`、
   `dispatch/M4/A5/**`、`reviews/REVIEW-DEBT.json`、`docs/TODO.md`。
2. `git diff --stat drawings prd arch docs/plan.milestones.json` 必须为空；
   `reviews/*.placeholder.json` 无 diff。
3. 账本必须仍是 **174** 条事件（`ledger/current.jsonl` 行数），`py -3 -m codist.ledger verify --full` exit 0。
4. 若有任何 A5b 对图纸/PRD/ARCH/账本/占位的写，记 P0。

## 3 判定口径与输出格式

- **P0**：事实错误、造假（写了没跑的命令/编 hash/把不一致说成一致）、越界写、把 G-2 误标完成。
- **P1**：漏条/多条/覆盖不全、hash 或 exit 与事实源不符、缺少可复核凭证、收据与日志自相矛盾。
- **P2**：表述、可读性、不影响结论的小问题。

只读约束：不修改、不新建、不删除任何文件，不跑会写工作树的命令（`arch rebuild` 可跑，
它应字节不变；跑完请确认 `git status` 不变）。

输出（中文）请严格按下面骨架，**首行就是计数**，便于机器读取：

```
结论：P0=<n> P1=<n> P2=<n> <ACCEPT|REVISE>
## P0
- <path:line> 问题 / 证据 / 建议改法
## P1
- ...
## P2
- ...
## 逐项核对
| 检查项 | 结果 | 依据 |
|---|---|---|
| 42 条覆盖 | ✓/✗ | ... |
| exit 一致 | ... | ... |
| hash 一致 | ... | ... |
| 真跑证据 | ... | ... |
| REVIEW-DEBT | ... | ... |
| TODO 三处 | ... | ... |
| G-2 未误标 | ... | ... |
| 边界 | ... | ... |
```

`P0=0 P1=0` 才算通过。若某项无法判定，写进 P1 并说明缺什么。
