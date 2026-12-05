# M5 D1 派工：冷启动入口图纸（DRW-0015 rev1 候选）

> 本轮**只出一张图**，不写实现、不写账本、不提交 Git；注册与代签由督导做。
> 产物：`dispatch/M5/D1/DRW-0015.candidate.md`（`codist/drawing@6`，`revision: 1`，`milestone: "M5"`）、
> `dispatch/DRW-0015/dry-run.md`（首次注册必需的干跑记录）、codex 收据、`dispatch/M5/D1/report.md`、`DONE.md`。

## 1 事实基线（开工前自己复跑确认，别凭记忆）

- 账本 **183**；工作树除本轮 ARCH rev7 已注册外干净（HEAD `1fec6a7`）。
- `PRD-0001` **rev21**：107 REQ / 131 AC，`prd_hash = e3570cc6ad51c21d0fc42e71cf8c67be9a988e142dae2a3c6d063f32d85ec4a5`。
- `ARCH-0001` **rev7**：`arch.registered` **seq183**，`arch_hash = 3765bdeeeaacd6d1beb246882a4bd4cc896587f54deb8b816e8697d5aaf81ff1`。
  rev7 相对 rev6 **只加了 5 个模块**：`__main__`(cli/gates)、`next`(cli/dispatch)、`next_model`(domain/dispatch)、
  `bootstrap`(io/tooling)、`impact_prd`(domain/spec-arch)；组件、层、ADR、选型、PRD pin 未动。
- `docs/plan.milestones.json` plan **rev12**；M5 = `REQ-32` + `REQ-102…107`（7 条）。
- 影响面 `(PRD rev21, ARCH rev7)` = `none`（`arch/impacts/PRD-0001.rev21__ARCH-0001.rev7.json`，seq 里已可查）。
- 全量离线 **2147 tests OK**；`prd check` / `arch check` / `milestones check` / `plan --check` /
  `sources check --prd` / `claims check --prd` / `impact check` / `ledger verify --full` 全 0。
- `prd check` 目前有 11 条 `E_AC_UNREACHABLE` **warning**（AC 命令指向尚未实现的模块/测试，含 AC-49 的
  `codist.next`）：这是「需求先于实现」的既有状态，**不是**本图要消掉的失败，也不要为此改 AC 或写 stub。

## 2 范围（本图只认这 7 条需求 / 7 条验收）

| 需求 | 验收 | 命令（逐字照抄） | 要点 |
|---|---|---|---|
| REQ-32 | AC-49 | `{python} -m codist.next` | 阶段、唯一建议动作、该加载的 skill、阻塞原因；不猜、不缓存、不取墙钟 |
| REQ-102 | AC-126 | `{python} -m codist.next --preflight --json` | 一次列全该阶段缺的制品（评审记录/占位/干跑/上游 pin/影响面记录）；不写账本；输出确定性排序 |
| REQ-103 | AC-127 | `{python} -m codist init demo` | 空目录骨架：prd/arch/drawings/docs/reviews/dispatch/ledger/reqdiscuss/<项目>/ + OWNERS.json；幂等、不改已有文件、不写事件 |
| REQ-104 | AC-128 | `{python} -m codist --help` | 统一入口与 `python -m codist.<module>` 等价；`--help` 可发现各阶段命令；安装后不设 PYTHONPATH 可用 |
| REQ-105 | AC-129 | `{python} -m codist prd confirm prd/PRD-0001.md` | 重算摘要写入 confirmation、不改被确认内容；重复执行幂等；内容不符退 2 |
| REQ-106 | AC-130 | `{python} -m codist.claims init --write` | 增量合并：既有 verdict 与摘要原样保留；只为新条款生成骨架；幂等；不带 `--reset` 不动既有 verdict |
| REQ-107 | AC-131 | `{python} -m codist.impact prd-candidates prd/PRD-0001.md` | 两版 PRD 的 REQ/AC 增删改确定性 diff → 已注册图纸 scope 映射到模块/组件 → 候选集；无图纸可映射必须显式写「无图纸可映射」 |

**范围外**（图里不要出现，也不要分配任务）：六处 AC 收紧（AC-08/48/69/70/81/111）、影响面 hold 自锁、
豁免到期（`docs/PORTABILITY-EXEMPTIONS.json`）、评审机器化与 16 条评审债（M6）、REQ-01…101 的任何验收。

## 3 任务骨架（按此切分；一条 AC 只由一个任务认领，不许"其他测试顺带"）

| 任务 | kind | 认领 AC | 归属模块（必须在 ARCH rev7 里） | 说明 |
|---|---|---|---|---|
| T01 | build | AC-49 | `next`、`next_model` | 只读账本与注册事实 → 阶段/唯一动作/skill/阻塞；纯函数判定在 `next_model`，CLI 在 `next` |
| T02 | build | AC-126 | `next_model`、`next` | `--preflight --json`：按阶段枚举缺口；输出确定性；不写盘 |
| T03 | build | AC-127 | `bootstrap`、`__main__` | `init`：骨架生成、幂等；不写派生物之外的东西 |
| T04 | build | AC-128 | `__main__` | 统一入口：子命令表、`--help`、与 `-m` 同退出码；`pyproject.toml` 加 `[project.scripts] codist` |
| T05 | build | AC-129 | `prd`、`prd_registration`、`prd_schema` | `prd confirm`：摘要重算 + 写入；幂等；不符退 2 |
| T06 | build | AC-130 | `claims`、`claims_store` | `claims init --write` 增量合并；`--reset` 需操作员确认；既有 verdict 字节不变 |
| T07 | build | AC-131 | `impact`、`impact_prd`、`drawing_registry`（只读） | `impact prd-candidates`：确定性 diff + scope 映射 + 「无图纸可映射」 |
| T08 | integration | 无独占 AC | 无 | 集成验证：全门禁 + 全量离线 + `plan --write` 再生 PROGRESS 的一致性 |

模块名不要另造：新建只允许上述 5 个（文件路径 `src/codist/{next,next_model,bootstrap,impact_prd,__main__}.py`）；
改既有模块就声明既有模块 id。`architecture.modules[]` 里每个模块都必须在某条 wiring 的 `module#attr` 左半出现。

## 4 drawing@6 硬要求（注册门逐条判，错了就红）

1. 顶层：`schema`、`drawing_id: "DRW-0015"`、`revision: 1`、`milestone: "M5"`、`title`（≤80）、
   `prd{id:"PRD-0001",rev:21,hash:"e3570cc6…"}`、`architecture.arch{arch_id:"ARCH-0001",revision:7,hash:"3765bdee…"}`、
   `entry`（一个已存在的任务 id）、`scope{req_refs,ac_refs}`、`forbidden`（非空数组）。
2. 每条 AC 的 `verify.cmd` 必须**逐 token**出现在某个被该任务 `traces.ac_refs` 认领的 `steps[].run.cmd` 里
   （`E_AC_NOT_EXECUTED`，静态匹配，不做实际执行；`{python}` 前缀照抄，不接受改写或换参数顺序）。
3. `steps[].run` 必须 `{id:"C-xx", cmd, expect_exit}`；`done_when.evidence` 只列 **run id**（`C-xx`），
   不列断言编号；`expected[]` 每条带 `kind:"machine"` 的 `run`（同一个 C-xx），且是**内容断言**。
4. `must_not` 写真正会回归的点；`deliverables` 用 `{produces,consumes,not_consumed}` 形状（`@6`）；
   `declarations.authority_of`：每个 build 任务至少 1 项，形如 `模块#函数`。
5. `architecture.layers[]` 的 id 只能用 ARCH 声明的六层（domain/service/io/cli/adapter/agent）。
6. `entrypoints[]`：每条新命令一个 EP，`invoke`/`e2e` 用 `{python} -m …`；`created_by` 恰一个任务；
   `resolution_by` 指向真正实现它的任务（含跨任务顺序），不要出现"没有入口的模块"。
7. **干跑记录** `dispatch/DRW-0015/dry-run.md`：必须出现 `rev1`（或本块 `drawing_hash` 前 8 位）；
   缺口编号列出、每条有「处置」行，且不得含 `未处置`/`待定`/`TODO`/`open`（否则 `E_DRY_RUN_OPEN`）。
   诚实的处置是「随施工轮 Txx 交付；本图不执行、不注册为已交付」，不许写"已执行/已验证"。
8. 本轮全部是 `build`/`integration`，**不要**用 `baseline`（baseline 只能用于真的已存在实现）。

## 5 验证（在临时副本里做；绝不写真实账本）

```powershell
# 1) 复制仓库到临时目录（排除 .git；保留 ledger/ 的 183 条事件）
$tmp = Join-Path $env:TEMP ("drw0015-" + (Get-Random))
robocopy . $tmp /E /XD .git /XF *.log | Out-Null
# 2) 放进候选与干跑
Copy-Item dispatch/M5/D1/DRW-0015.candidate.md (Join-Path $tmp "drawings/DRW-0015.md") -Force
New-Item -ItemType Directory -Force (Join-Path $tmp "dispatch/DRW-0015") | Out-Null
Copy-Item dispatch/DRW-0015/dry-run.md (Join-Path $tmp "dispatch/DRW-0015/dry-run.md") -Force
# 3) 校验（在临时副本根目录、带 $env:PYTHONPATH 指向副本 src）
py -3 -m codist.drawing check --stage list drawings/DRW-0015.md   # 必须 0
py -3 -m codist.drawing check --stage full drawings/DRW-0015.md   # 必须 0，副本账本 183 -> 184
```

- 若 `--stage full` 报结构错，先修结构，不要靠调低 stage 绕过。
- 记录副本的 `drawing_hash` 与 `drawing.validated` seq 进 report；真实仓库账本仍必须是 **183**。
- 参考同族样例：`drawings/DRW-0014.md`（`@6`、pin、8 任务）、`dispatch/DRW-0014/dry-run.md`（干跑格式）、
  `docs/DRAWING-CODES.md`。

## 6 codex 评审（只读）

- 先写 `dispatch/M5/D1/codex-task.md`，要求判：
  ① 7 条 AC 是否逐条真实绑定到 step、无一条靠"其他测试顺带"；
  ② 任务拆分是否可施工、模块/层/pin/wiring 是否合法、有没有范围外内容；
  ③ 干跑处置是否诚实（未实现不得写成已执行）；
  ④ 统一入口与 `-m` 等价的语义、退出码、`--help` 是否写死；
  ⑤ `prd confirm`、`claims` 增量合并、`prd-candidates` 的幂等/拒收是否各有反例步骤；
  ⑥ T08 的集成命令能否真跑、有没有把"没跑"写成"已跑"。
- 命令（提示从 stdin 进，输出文件更新前不要写 DONE）：

```powershell
Get-Content dispatch/M5/D1/codex-task.md -Raw -Encoding UTF8 |
  codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist `
  -o dispatch/M5/D1/codex-r1.md -
```

- 最多 4 轮，到 **P0=0 / P1=0**；每轮单独存 `codex-r<N>.md`；P2 在 report 里逐条处置（修/不修+理由）。
- codex 可能 20+ 分钟：等它真返回再写下一步；**不要**把 codex 没返回当成通过。

## 7 硬边界

1. 不写真实 `ledger/`；不 `git add/commit`；不注册（`--stage full` 只在临时副本跑）。
2. 不改 `prd/**`、`arch/**`、`drawings/**`、`docs/plan.milestones.json`、`docs/MILESTONES.draft.md`、
   `src/**`、`tests/**`、`reqdiscuss/**`、`reviews/**`、`arch/impacts/**`。
3. 只写：`dispatch/M5/D1/**` 与 `dispatch/DRW-0015/dry-run.md`。
4. 不碰 13 张已注册图与其收据；不重跑 `closure check`；不跑 `claims init --write`（真实仓）。
5. 不伪造授权：本轮不需要你向操作员请示；遇到边界外的判断写 `dispatch/M5/D1/blocked.md` 并停。
6. 中文 UTF-8 + LF；机器字段与文件名 ASCII；不写机器路径到仓库内容里（临时副本路径只在 report 里写相对形式）。

## 8 DONE 前自检（写进 report）

- 副本 `--stage list` / `--stage full` 均 0；真实仓库 `prd check`（0 + 已知 11 warning）、`arch check` 0、
  `milestones check` 0、`plan --check` 0、`ledger verify --full` 0。
- 「AC → 任务 → step id → 命令」矩阵 7 行齐全。
- 干跑缺口表：编号、缺口、处置（Txx 交付，本图不执行）。
- codex 每轮：命令、`P0/P1/P2`、结论；P2 处置表。
- 待督导裁决项（没有就写"无"）。
- `DONE.md`：一句话结论 + 未决项，最后一行写（在 codex 输出落盘之后）。
