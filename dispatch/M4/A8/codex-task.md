# A8 codex 评审任务（只读）

## 你是谁 / 硬边界

你是 codist 仓库 A8 轮的**只读评审**。仓库根 `F:\codist`，分支 `main`。
派工基线 HEAD `08de323`；当前 HEAD 应是 `12d18e1`（在基线上只多了一次
“A8 任务书”提交：`dispatch/M4/A8/prompt.md` + `dispatch/M4/dispatch.md` 的一段）。
账本必须是 **175** 条、本轮 **0** 条新事件。

**你不许写任何文件、不许提交 Git、不许改已注册产物**（`prd/**`、`drawings/**`、
`arch/**`、`docs/plan.milestones.json`、`reviews/**`、`docs/closure/**`）。
所有结论只依据仓库内容与只读命令；不要相信作者自述，逐条自己验。

## 本轮声称（要你判真假）

A8 把“需求讨论 → PRD → ARCH → 里程碑 → 图纸”的**能力覆盖**做成一份可复跑的机器收据：

- 主链五阶段 + 账本/收口共 **25 条机器门禁**，本次全部 exit 0；
- PRD rev19 有 **101 条 REQ / 125 条 AC**；13 张已注册图纸认领 **85 REQ / 101 AC**；
  未覆盖的 **16 REQ / 24 AC** 全部落在 M5/M6 计划内；
- `docs/closure/M4.json` 与账本 **seq175** 的 `milestone.closed` 一致；
- 脚本只读：跑前跑后受保护路径与账本不变；
- 评审（M5）与 6 条作者体验（M6）**不在本轮**，`reviews/` 只有占位/债务。

## 交付物（都在 `dispatch/M4/A8/`）

- `coverage_check.py`：只读检查器，默认 exit 0，输出 `coverage.json` + `logs/`；
- `COVERAGE-RECEIPT.md`：结论、五阶段表、覆盖数字、不覆盖清单、复跑方式、未验；
- `coverage.json`：结构化结果；`logs/coverage.txt`、`logs/gate-*.txt`：门禁原始输出；
- `report.md`：给督导的复跑清单（评审前必须存在）；
- `DONE.md`：按流程**只在 codex 达到 P0=0/P1=0 之后**才写，所以评审时它还不存在，
  这是预期行为，不算缺失。

## 本轮（round 3）重点复核的前两轮 P0

round 1 / round 2 一共报了 3 条 P0，都已改，请逐条验：

1. **输出路径越界**：`--json` / `--logs` 必须解析到 `dispatch/M4/A8/` 内，否则**运行前**
   exit 3（挡 `..` 与符号链接）。请实跑
   `py -3 dispatch/M4/A8/coverage_check.py --json ledger/current.jsonl`、`--logs ledger`。
2. **`plan --check` 的 `ledger/.lock` 写路径**：只读工作区里 `codist.plan --check` 会因
   `O_RDWR` 打开 `.lock` 失败；脚本保留原始 exit/输出，再用**同一 `derive` / `render`**
   的无锁只读等价检查，结果放进该门禁的 `fallback` / `degraded` 字段。没有吞错、没有把
   原始失败改成 0。本轮交付的 `coverage.json` 在可写工作区生成，原生 exit 0、无回退。
3. **日志子文件的链接逃逸**：写入前枚举**全部**输出文件（`coverage.json`、`gate-*.txt`、
   `snapshot-*.json`、`coverage.txt`），逐个做真实路径 + 硬链接校验；写入统一改为
   “同目录临时文件 + `os.replace`”，即使目标名是链接也只替换目录项。写完日志后再取
   第三份受保护路径快照（`read_only.after_write`）。请尝试把 `logs/coverage.txt` 或某个
   `gate-*.txt` 预置成指向 `ledger/current.jsonl` 的链接（**在临时副本里做，不要动真账本**），
   确认脚本运行前 exit 3、账本不变。

## 必查项（逐条给结论，可引用行号）

### A. 数字是否由脚本从文件/账本现算

1. `coverage.json` 的 `coverage.prd.req_total=101` / `ac_total=125` 是否等于
   `prd/PRD-0001.md` 机器块里 `requirements` / `acceptance` 的实际长度；
2. `drawings.registered_count=13` 是否等于 `drawings/REGISTRY.json` 的**去重**
   `drawing_id` 数（注意同一个 id 有多个 revision）；
3. `covered=85/101` 是否等于 13 张图 md 机器块 `scope.req_refs` / `ac_refs` 的并集
   与 PRD id 的交集；`uncovered` 是否等于 PRD 全集减去该并集；
4. `uncovered` 分组：16 条 REQ 是否都在 `docs/plan.milestones.json` 的 M5/M6；
   24 条 AC 是否都能通过“所属 REQ 的里程碑”落到 M5/M6；
5. `by_milestone` 各里程碑 total 相加是否等于 101 / 125，covered+uncovered 是否等于 total；
6. 抽查至少 3 张图（建议含 DRW-0014 与一张 M2 图）：`COVERAGE-RECEIPT.md` 里
   引用的数字与 `coverage.json`、与 md 机器块是否一致。

**判红（P0）**：任何数字是手抄/写死、或与文件现算不符；把 `covered+uncovered=total`
当结论却不真算。

### B. 有没有把“计划中”冒充“已覆盖” / 把占位写成“已评审”

1. `COVERAGE-RECEIPT.md` 是否明确写“未覆盖 16/24 是 M5/M6 计划、不是缺口”，
   而不是含糊成“已全覆盖”；
2. 是否明确写 `reviews/` 只有 **4 个 placeholder**、`REVIEW-DEBT.json` **16 条未清**，
   且**不是“已评审”**；
3. 是否明确写 PRD rev19 / ARCH rev4 / DRW-0014 仍是**占位**；
4. 是否明确写 agent 评审归 M5、6 条作者体验归 M6，本轮不做。

**判红（P0）**：把 M5/M6 的需求算进 covered；把占位/债务写成已评审。

### C. 五阶段门禁是否真跑

1. `coverage.json.gates.items` 是否有 **25** 条、每条有真实 `exit`、`first_line/last_line`；
2. 逐条对照 `logs/gate-*.txt`：文件里的 `cmd` / `exit` 是否与 JSON 一致；
   是否覆盖了 `sources check --prd`、`registry rebuild --check`、`ledger verify --full`；
3. 13 张图是否逐张跑了 `drawing check --stage list`（而不是只跑 1 张或全没跑）；
4. 有没有把 `prd check` 的 11 条 `E_AC_UNREACHABLE` warning 当成失败或藏起来
   （它们指向 M5/M6 未实现模块，exit 0 是正确口径；但必须可解释）；
5. 门禁命令是否用 `{python} -m codist.*` 入口，而不是绕过校验器的自写断言。

**判红（P0）**：门禁没跑却报 0；exit/日志对不上；跳过了 `--prd` / `registry --check` / `ledger verify`。
**判黄（P1）**：门禁跑了但没留原始输出，或输出与 JSON 摘要无法对上。

### D. 收口对账是否真对账本 seq175

1. `docs/closure/M4.json` 的 `ledger_seq` 是否 **175**、`evidence_digest` 是否是
   `837da70d…`；
2. 账本 `seq=175` 的事件是否是 `milestone.closed`、`payload.milestone_id=M4`、
   `payload.evidence_digest` 与上面一致；
3. 用 `docs/closure/M4.json` 的 `evidence`（59 条）重算 `evidence_digest` 与
   `content_digest`，是否分别等于文件里的两个摘要；
4. 作者是否**说清楚** `content_digest` 不在事件 payload 里（`ledger_core` 只校验
   `evidence_digest`），所以它是“从投影重算”而非“抄事件”；
5. 是否把“未重跑 closure”写进“未验”节。

**判红（P0）**：只看 `docs/closure/M4.json` 自洽就宣称“与账本一致”；
把 `content_digest` 说成账本事件字段。

### E. 脚本是否只读

1. 跑 `py -3 dispatch/M4/A8/coverage_check.py --no-write` 前后，
   `git status --porcelain` **除 `dispatch/M4/A8/` 外**无变化；
2. `ledger/current.jsonl` 仍是 **175** 行、最后一条 `seq=175`；
3. `coverage.json.read_only.unchanged=true`，且 `before/after` 的
   `guarded_digest`、`ledger_events`、`git_status_*` 相同；
4. 脚本是否只写 `dispatch/M4/A8/`（`--json/--logs` 默认值，且**显式拒绝** A8 外的
   路径，含 `..`、符号链接；**全部输出文件**含 `logs/` 子文件，含硬链接）；
5. 只读工作区下 `plan --check` 的 `ledger/.lock` 问题是否**记录原始失败**并用同一
   `derive/render` 的无锁等价检查回退（不跳过、不吞错）；
6. 写入是否用原子替换、写日志后是否再取 `read_only.after_write` 受保护快照；
7. 两次默认运行 `coverage.json` 是否除 `generated_at` 外逐字节相同。

**判红（P0）**：脚本会写真实账本/已注册产物；或只读证据是手工填的、不是跑前跑后实测。

## 允许的只读命令（示例）

```powershell
git rev-parse --short HEAD; git status --porcelain; git diff --stat
(Get-Content ledger\current.jsonl | Measure-Object -Line).Lines
Get-Content ledger\current.jsonl -Tail 1
Get-Content dispatch\M4\A8\coverage.json -Raw -Encoding UTF8
Get-Content dispatch\M4\A8\logs\coverage.txt -Raw -Encoding UTF8
py -3 dispatch\M4\A8\coverage_check.py --no-write
```

`--no-write` 只跑门禁与读文件，不落任何输出；默认跑会重写 `coverage.json`/`logs/`，
**不要**在评审里用默认跑（会动 A8 的交付物）。

## 输出格式

按严重度列 findings，每条写清**位置 + 事实 + 为什么算该级 + 最小修法**：

- `P0`：假数字、假门禁、违反只读、把计划/占位冒充完成；
- `P1`：交付物缺失或关键结论不可复核（含“未验”没写）；
- `P2`：措辞、可读性、稳健性（不阻塞）。

最后一行必须是：

```text
VERDICT: P0=<n> P1=<n> P2=<n> ACCEPT|REJECT
```

`ACCEPT` 仅当 `P0=0 且 P1=0`。
