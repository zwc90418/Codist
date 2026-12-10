# 派工模板（dispatch prompt）

复制下面整段到 `dispatch/<图纸>/<任务>/prompt.md`，把 `<>` 填掉即可。配套规则见
`docs/roles/SUPERVISOR.md`「派工与评审通道」与 `docs/roles/WORKER.md`；RUN8 暴露的两条流程事故（报告先于评审落盘、`gates.log`
手记时刻被当成真实调用时刻）见 `dispatch/RUN8/sup-correction.md`。

## 模板

````markdown
# <任务名>：<一句话目标>

你是本仓施工 worker。这一轮只做 `<范围>`，不碰 `<禁区>`、不 Git。

## 事实（可复核，写 file:line 或命令输出）

- `<file:line>` 说 `<现状>`；`<file:line>` 给出 `<正确口径>`。

## 要做的事

1. ...
2. ...

## 派发与提交合同

- **三轴**：抄录工具给出的 `worker_type=<类型>`、`artifact_kind=<制品>`、`stage=<阶段>`。督导用 `codist.next` 或派发工具的必填阶段参数派发。一次一个制品，worker 只核对阶段。不符报 `BLOCK_ROUTE_MISMATCH`，无 `dispatch.started`。四类阶段序列见 [WORKER.md · Submit](WORKER.md#submit--按阶段提交并补齐评审)。
- **通道组**：工具按 `worker_type` 配置或全局默认选择 `{vendor, model, effort, channel}`，按优先级串行探针，取第一组通过者。施工轮从 `dispatch.started` 取实际组 ID、`config_digest` 和提示词 SHA-256，原样写进报告与收据。worker 无权改配置或选组。探针全失败时，`dispatch.requested` 之后由督导侧工具只追加 `dispatch.deferred{dispatch_id, worker_type, artifact_kind, stage, tried_groups, reason}`，无 `started`/`ended`，不增加 `attempts`、不消耗预算。fold 从 `deferred.at` 推算退避。
- **激活与干跑**：施工代码派发须指向已激活图纸版本的 current 任务。督导在注册后写 `drawing.activated{drawing:{id,rev}}`，以 `(id,rev)` 去重，旧版不能放行新版。干跑三轴固定为 `code / drawing / 已出图未开工`，只读 runner 豁免激活和 current 前置。worker 无仓库写权，回报任务边界、判据映射与缺口。督导或工具写 `dispatch/<图>/dry-run.md`，绑定图纸内容哈希与 `at`，且 `at` 早于该图注册时间。干跑不提交、不进提交门，`review=not_applicable`。
- **提交门与 review type**：制品类交草稿、`codist/review@2` 报告、findings 清单、收据。讨论阶段评审豁免，记 `review=not_applicable`。其余制品缺报告、内容哈希不符、P0/P1 未清、argue 未裁决、worker 自挂 P2 债或 P2 申请未经督导接收落账，均拒绝提交。P2 的 owner 和到期由督导确定，`waive` 只由督导发。需求用 `prd`、架构用 `arch`、工程管理按制品用 `milestones` 或 `drawing`、代码用 `code`。代码 worker 首次提交代码和收据并豁免制品提交门，在 `reviewing` 补齐 `type=code` 报告和 findings 后才可 `accepted`。
- **里程碑收口**：从 M7 起汇总每条踩坑对应的 skill 或文档原行与修改行，附冷启动复跑和撞墙计数。`rerun.record` 必须绑定 `codist/run-baseline@2`，记录及至少两份证据的文件字节 SHA-256 均须可复算。证据中恰好一份 `gates.log`（文件名不区分大小写），用校验过的日志字节按 `<run_id> | ... | exit=N` 逐行复算并核对 `gate_calls` 和 `gate_nonzero`，忽略 `ANNOTATION` 和其他运行前缀；本次格式有误、没有调用行或仅报计数均拒绝收口。`wall_hits` 须等于非零门禁调用数。M7 建 baseline，后续与上轮对比。零踩坑写明「无新增踩坑」并列出复查行。教学债列 owner、到期并在收口前清零。`review.status` 可写 `completed` / `attempted` / `not_run`；缺省 `completed`。`attempted` 表示尝试过但没有有效报告，`not_run` 表示未运行；两者都不等于零缺陷。见 [WORKER.md · Teaching](WORKER.md#teaching--用教学增量和冷启动证据收口)。

- **冷启动/沙箱评审**：worker 不调用 `codex exec` 自评审（内层沙箱会 `os error 5`，下文「自评审」的调用不适用于此类轮次）。督导用 `py scripts/review_sandbox.py --root <沙箱> --prompt <review-task.md> --out <codex-r1.md> --add-dir <dispatch>` 在沙箱外发起只读评审；评审报告落盘后，worker 才注册/收口。

## 硬规矩（违反任何一条本轮作废）

1. **只在范围内工作**：只写 `<允许路径>`；不碰 `prd/ arch/ drawings/ ledger/ reviews/`（按本轮调整）；不 Git。
2. **不伪造证据**：不编造命令输出，不手改账本 / REGISTRY / 图纸机器块，不把没跑的测试写成已跑。
3. **报告只能在评审产物落盘后写（仅施工轮）**：`codex-r*.md` 存在且被报告引用前，状态只能写
   `STATUS: blocked`（写进 `blocked.md`；不要提前创建 `report.md`）。`report.md` 只在全部被引用的
   `codex-r*.md` 都存在后写成：首行 `STATUS: done`，逐份引用评审文件路径，评审轮次与
   P0/P1/P2 计数必须与落盘文件逐条对得上。
4. **`gates.log` 只许工具/命令追加**：人工补记必须带 `ANNOTATION` 标记，且**不写精确时刻**
   （写「补记于第 N 条命令之后」，或直接省略时间）；工具行不得事后改写。派工方写的
   `run/baseline.md` 只读，不改不删。
5. **验收不可删**：不许为了过门删步骤 / 删交付物 / 删 AC case / 把 red 改成 green；
   施工卡住就写 `blocked.md` 的 `STATUS: blocked` + 卡点，干跑缺口随只读回报交给督导。
6. **不建宿主 Goal**：严禁启用宿主 Goal / `/goal` / Stop-Hook 自循环；worker 写完 `report.md` 立即收尾回 idle。
7. **长程推进入队后结束 Turn**：长程目标只由 `codist.supervisor` 持有；入队（`supervisor queue add`）或派工完成后立即结束 Turn 等待唤醒，不 `sleep` 硬扛。

## 要读的文件

- `AGENTS.md`（总纲）、`docs/roles/WORKER.md`（worker 必读）、`skills/codist-flow/SKILL.md`、`docs/DRAWING-CODES.md` 的相关小节。
- 本任务引用的实现：`<file>`。

## 证据（命令 + 退出码 + 原始输出）

以下落盘命令仅用于施工轮。干跑由 worker 只读回报判据和缺口。

```bat
set PYTHONPATH=src
py -m unittest <新测试> -v   > run/01-unittest-new.out 2>&1
py -m unittest discover -s tests -t .   > run/02-unittest-all.out 2>&1
<门禁命令>   > run/03-gate.out 2>&1
```

每条调用按硬规矩 4 的格式追加到 `run/gates.log`，并保留上面这些 `.out` 原始输出。

## 自评审（仅施工轮必须，评审未落盘不得写 done）

干跑记 `review=not_applicable`，由督导或工具只写 `dispatch/<图>/dry-run.md`，
不写评审题目和评审报告。以下步骤仅用于施工轮。

题目写 `dispatch/<图纸>/<任务>/review-task-r1.md`，只读、不跑测试套件（**不写裸 `codex`**，见 D-CH13；优先用固定入口 `scripts/review.py` 或 `cmd /c codex exec`）：

```powershell
py -X utf8 scripts/review.py --prompt-file dispatch/<图纸>/<任务>/review-task-r1.md --out dispatch/<图纸>/<任务>/codex-r1.md --model gpt-6.2-sol --effort xhigh --timeout 1800
```

若直接调用 CLI，必须走 `cmd /c codex exec`（不要写裸 `codex`）：

```powershell
Get-Content dispatch/<图纸>/<任务>/review-task-r1.md -Raw -Encoding UTF8 | cmd /c codex exec --skip-git-repo-check -m gpt-6.2-sol -c model_reasoning_effort="xhigh" -s read-only -C <repo> -o dispatch/<图纸>/<任务>/codex-r1.md -
```

`--skip-git-repo-check` 不能省（仓库不在 codex trusted 列表时会直接失败）。
**不要传 `-c model_provider=...`**：2026-12-03 起 codex 走官方账号登录，供应商由 `config.toml` 默认决定；
项目内 `.codist/agents.json` 的 codex 组用 `"provider": "openai"`（旧值 `custom` 已失效）。
P0/P1/P2 修完再复审一轮（`codex-r2.md`），P3 记录。

## 回执

干跑的唯一记录是 `dispatch/<图>/dry-run.md`，记 `review=not_applicable`，
不另写评审题目、评审报告或施工回执（`report.md`、`receipt.md`、`blocked.md`）。
以下步骤仅用于施工轮。

`report.md`（首行 `STATUS: done`）+ `receipt.md`：改了哪些行、每条改动对应的实现 `file:line`、
测试通过情况、全量套件结果（tests/失败数）、评审计数、明确没碰的目录与「没 Git」。
评审未完成时只写 `blocked.md`（首行 `STATUS: blocked`），不写 `report.md`。

**证据表行格式（红步骤必填，督导核验按此取值）**。红步骤（`expect_exit != 0`）必须在 `report.md`
的表格里留一行，六列依次为：门禁编号、意图（`red`/`green`）、命令、退出码、`run/*.out` 副本路径、
64 位 SHA-256。示例：

```
| C-01 | red | `py -m unittest tests.test_x.Demo.test_red` | `1` | `run/17-r3-C-01-red.out` | `8cd323e7…（64 位）` |
```

- 该行必须能在 `dispatch/<图>/<任务>/run/` 下指到真实文件，且文件的 SHA-256 与 receipt 里
  `output_sha256` 一致；文件 mtime 必须早于实现改动（先红后绿）。
- 列序不强制（消费者按形状取：恰好一个 `run/*.out`、一个退出码、一个 64 位 hash），但六列最省事。
- `run/gates.log` 行与输出里的 `actual_exit:` 尾行**可选**：写了必须一致，没写不阻断。
````

## 硬规矩 3：报告只能在评审产物落盘后写

以下验收细则仅适用于施工轮。

**文件级可判事实（这些能查、可以写进验收）**：

1. 被引用的每一份 `codex-r*.md` 真实存在；报告里的轮次数 = 文件份数。
2. 报告的 P0/P1/P2 计数与每个评审文件里**逐字写出**的计数一致；评审文件没给计数时按原文摘录，
   不许自己补。
3. 评审未跑完时只能有 `blocked.md`（`STATUS: blocked`）。若 `report.md` 在评审落盘前就已存在，
   无论内容如何，直接判流程违规——这就是 RUN8 的形状（21:10:30 写 done，`codex-r1.md` 21:15:49 才出现）。

**文件级判据证不了什么（不要冒充）**：文件存在、mtime、"我最后写的"都不能证明报告**只写一次**，
也不能证明写入发生在**评审完成之后**（而不是评审文件创建之前）。这些属于下节的「可验收事实清单」。

## 硬规矩 4：`gates.log` 只许工具/命令追加

**文件级可判事实（这些能查、可以写进验收）**：

1. 每个非 `ANNOTATION` 行都带 `out=run/<seq>-<slug>.out` 与 64 位 sha256；该文件存在且哈希一致。
2. `ANNOTATION` 行不带精确时刻：不写 `HH:MM[:SS]`，不写 `YYYY-MM-DDTHH:MM`；只写
   「补记于第 N 条命令之后」或省略时间。需要时间基准时引用账本/REGISTRY 里工具写入的 UTC 事件时间。
3. 旧行不得改写：要更正就另起 `ANNOTATION` 行。

**文件级判据证不了什么（不要冒充）**：`.out` + sha256 只证明字节一致，不能证明它来自这条命令、
同一次调用或该退出码；日志本身也不能证明"是工具写的、之后只追加"。这些属于下节的事实清单。

## 可验收事实清单（现场拿不到 → 不能声称已核验）

| # | 需要的事实 | 从哪来 | 拿不到时 |
|---|---|---|---|
| F1 | 每轮评审的**完成时间**（评审进程 exit），不是文件创建时间 | 会话事件 / 工具日志 | 不得用 mtime 代替 |
| F2 | `report.md` 的**写入次数与各次时间**（应为 1 次且晚于 F1） | 会话的文件写入事件 | 不得声称「只写一次 / 写在评审后」 |
| F3 | `gates.log` 每一**非 `ANNOTATION` 行**的**调用 ID**（同一次命令执行） | 命令 wrapper / 会话事件 | 不得声称「同次调用」 |
| F4 | `gates.log` 的**非 `ANNOTATION` 行**是否由**工具/命令自己写入**；所有行（含 `ANNOTATION`）之后是否只追加 | 工具入口 / 会话事件 | 不得声称硬规矩 4 已成立 |

派工方在派工时写 `run/baseline.md`：`report.md` / `blocked.md` / `codex-r*.md` 是否存在、
`gates.log` 行数；worker 只读。基线能证明「派工时没有这些文件」，**不能**证明「之后没有短暂写过」。

## 做不到就写不可验收

- F1–F4 任一条现场拿不到（F3/F4 只针对非 `ANNOTATION` 行；`ANNOTATION` 只需满足只追加、不写
  精确时刻）：**不许写「已核验 / 已证明」**；只写 `blocked.md`（首行 `STATUS: blocked`），在
  `blocked.md` 里点名缺的是哪条事实、缺在哪一步。**不要创建 `report.md`**——评审已完成但事实
  拿不到时也一样，否则会与「报告只写一次、写在评审之后」冲突。
- 不得用文件存在、mtime、sha256、`Get-FileHash` 的通过结果冒充 F1–F4。
- 只有督导明确授权收口时，才允许把这类缺口写进报告的「已知边界」一节并写 `STATUS: done`；
  `report.md` 此时才创建（同样只写一次），正文必须逐条列出未证事实与影响，不能写成
  「顺序已证明 / 来源已证明」。

## 收尾检查（派发前自查）

- [ ] 范围与禁区写成了路径，不写「相关文件」这类模糊词。
- [ ] 证据命令给出原始输出重定向（`> run/NN-*.out 2>&1`）与全量套件命令。
- [ ] 自评审命令带 `--skip-git-repo-check`、read-only、`-o <out.md>`。
- [ ] 回执区分 `blocked.md` 与 `report.md`，评审计数与落盘文件的对应关系写清了。
- [ ] 可验收事实清单（F1–F4）里拿不到的事实，是否已写进 `blocked.md` 并点名，或按督导授权写进
      报告「已知边界」（`ANNOTATION` 行不套用 F3/F4）。
- [ ] 没有把「工具会做的事」写成「worker 保证的事」。

## codex 通道（2026-11-18 起，操作员定）

worker 与 review 都走 codex CLI，不再是 DSH 会话。差异与硬约束：

| 项 | worker | review |
|---|---|---|
| 命令 | `Get-Content -Raw <prompt.md> \| cmd /c codex exec --skip-git-repo-check -m gpt-6.2-sol -c model_reasoning_effort="xhigh" -s danger-full-access -C <repo> -o <out>.md -` | `py -X utf8 scripts/review.py --prompt-file <review-task.md> --out <out>.md --model gpt-6.2-sol --effort xhigh --timeout 1800`（或 `cmd /c codex exec` + `-m gpt-6.2-sol` + `-s read-only`，不写裸 `codex`） |
| 写权 | 合同白名单 + 督导 `git diff` 复核（`danger-full-access` 下没有沙箱兜底，别再写 `workspace-write`：那里 `tempfile.mkdtemp` 目录不可写，整套件成片假红，见 `dispatch/M10/dispatch-channel-rule.md` §3） | 只能写 `dispatch/<任务>/**` |
| 自评审 | **不能**：codex worker 里起不了嵌套 codex（`failed to initialize in-process app-server client: 拒绝访问`），评审必须由督导另起一条 sol/xhigh 命令 | — |
| 解释器 | worker 侧用 `python`（它环境里 `py` 启动器不可用） | 只读，不需要 |
| 噪声 | PowerShell 抓 stderr 会带 `System.Management.Automation.RemoteException` 前缀，只是观感，判据看退出码与文件字节 | — |

派工要点：

- 提示从 stdin 传（`-` 作为 PROMPT），`-o` 落最终答复；控制台流重定向到 `dispatch/<任务>/console.log`，
  它是排障用的，**不是**判据。
- 合同里写死「不跑全量套件」：codex worker 会自己起 `unittest discover`，那会与督导的复跑抢锁。
- 合同里写死「不写 Git」：它默认会用 `git` 看状态，但写操作一律禁止。
- worker 的 `report.md` 用 `STATUS: done | partial | blocked`；`partial` 必须逐项说明没做完的原因
  与证据路径——C3A 的第一轮就是 `partial`（断言写过头，两条红灯），照实写比写绿灯有用。
- 评审结论的严重度口径与 DSH 通道一致（P0 不可复现 / P1 假绿假红 / P2 漂移 / P3 文字）。
- 一轮评审之后若 P0/P1 非空：先起 worker 修，再起新一轮 review；**不要**让同一条 codex 命令
  既修又评（它无法自我评审）。
