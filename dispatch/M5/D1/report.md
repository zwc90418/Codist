# DRW-0015 rev1 报告

## 0 结论

**BLOCKED。** 按督导补正，候选**不写 `confirmation`**（签名是督导权限）；候选机器块、8 任务拆分、
7 条 AC 的逐字 step 绑定、模块/层/pin/入口/wiring、干跑处置在临时副本里都过了；
`audit --no-strict` 为 **pass / 0 findings**。严格 `--stage full` 在签名前报
`E_CONFIRMATION_MISSING` 是预期，但 `--stage list` 仍有两个图外前置缺口，不能在本轮写权内清零。

- `E_DECISION_MISSING /prd`：PRD-0001 rev21 还没有已注册图钉它，首图需要
  `reviews/PRD-0001.rev21.review.json`；当前只有占位。
- `E_AC_UNREACHABLE`：AC-49 指向的 `src/codist/next.py` 尚未实现；本轮明确只出图。

因此没有 `drawing.validated` 事件，没有副本 seq 可记；真实账本仍 **183**。候选与干跑已落盘；
督导签完后在真实仓库跑 full。

## 1 事实基线（本轮复跑）

| 项 | 结果 |
|---|---|
| 工作树 | HEAD `1fec6a7`；ARCH rev7 已注册（seq183），其余为本轮派工/候选未跟踪文件 |
| 账本 | 真实 `ledger/current.jsonl` **183** 条；副本演练前后仍 183 |
| PRD | `PRD-0001` rev21，107 REQ / 131 AC，`prd_hash=e3570cc6…` |
| ARCH | `ARCH-0001` rev7，`arch_hash=3765bdee…`，`arch.registered` seq183；只新增 5 模块 |
| 计划 | `docs/plan.milestones.json` rev12；M5 = REQ-32 + REQ-102…107 |
| 影响面 | `arch/impacts/PRD-0001.rev21__ARCH-0001.rev7.json`，等级 none |
| 全量离线 | `{python} -m unittest discover -s tests -t .` → 2147 tests OK |
| 门禁 | `prd check` 0（11 条既有 `E_AC_UNREACHABLE` warning）、`arch check` 0、`milestones check` 0、`plan --check` 0、`ledger verify --full` 0 |
| 需求侧 | `sources check --prd prd/PRD-0001.md` 0、`claims check --prd prd/PRD-0001.md` 0、`impact check` 0 |

> 注：派工单把 AC-126 写成 `{python} -m codist.next --preflight --json`，但 PRD rev21 实际
> `verify.cmd` 是 `{python} -m codist next --preflight --json`（统一入口，空格）。本图按 PRD
> 逐字绑定；这也是静态 AC 门能过的原因。

## 2 候选事实

| 项 | 值 |
|---|---|
| 文件 | `dispatch/M5/D1/DRW-0015.candidate.md` |
| schema / rev / milestone | `codist/drawing@6` / 1 / `M5` |
| title | `M5 冷启动入口：next/init/统一入口/PRD 确认/claims 合并/影响候选`（45 字） |
| drawing_hash | `2b5041d9939467ccebbc61be3937a959e9282df0d793c0e3205baa3f65870307` |
| 任务 | T01–T08（7 build + 1 integration，无 baseline） |
| scope | REQ-32、REQ-102…107；AC-49、AC-126…131 |
| 模块 | 5 新建 + 7 既有；12 个模块都有 wiring 端点 |
| 入口 | EP-01…EP-07；7 条入口各恰一个 `created_by`；EP-02/EP-03 有 `resolution_by` |
| wiring | 15 条（W-01、W-03…W-16；W-02 已因 T01/T02 单一属主拆分删除，W-15 接下限纯函数、W-16 接 impact check 消费者） |

### 2.1 单一模块属主的收窄

派工单表格把 T01/T02 都指向 `next` + `next_model`，把 T03/T04 都指向 `__main__`。当前
`ownership` 的模块属主按模块名归并，同一模块不能被两个任务声明。为避免 `E_OWNER_DUPLICATE`，
本图收窄为：

- T01 只拥有 `next#main`（`next` CLI；默认阶段判定在本模块，`--preflight` 懒加载 next_model）；
- T02 只拥有 `next_model#preflight_document`（预检纯函数）；
- T03 只拥有 `bootstrap#init_skeleton`；T04 只拥有 `__main__#main`。
- EP-02 `created_by:T04`（统一入口创建者），`resolution_by:["T02"]`（预检行为实现者）；
  EP-03 `created_by:T03`，`resolution_by:["T04"]`（统一入口解析者）。

这是对派工骨架的**实质收窄**：T01 不再声明 `next_model` 的 `authority_of`，`next_model` 归 T02。
是否接受这一收窄，请督导/评审裁决；不接受时要改派工骨架，而不是靠两个函数名绕过模块属主。

## 3 AC → 任务 → step → 命令

| AC | 任务 | step.run.id | 命令（PRD verify.cmd 逐字） |
|---|---|---|---|
| AC-49 | T01 | C-01 | `{python} -m codist.next` |
| AC-126 | T02 | C-01 | `{python} -m codist next --preflight --json` |
| AC-127 | T03 | C-01 | `{python} -m codist init demo` |
| AC-128 | T04 | C-01 | `{python} -m codist --help` |
| AC-129 | T05 | C-01 | `{python} -m codist prd confirm prd/PRD-0001.md` |
| AC-130 | T06 | C-01 | `{python} -m codist.claims init --write` |
| AC-131 | T07 | C-01 | `{python} -m codist.impact prd-candidates prd/PRD-0001.md` |

T08 不新增独占 AC；`traces.ac_refs` 只复跑 AC-126（C-02）作为整轮收口，主证明仍在 T02。
AC-49/AC-128 的 machine 断言不绑裸模块/`--help`，分别绑 T01/C-02、T04/C-02 的内容测试；
AC 命令本身仍逐字在 C-01。

## 4 副本验证结果

在 `%TEMP%\drw0015-*` 副本（不含 `.git`，保留 183 条账本）里：

| 命令 | 结果 |
|---|---|
| `{python} -m codist.drawing check --stage list drawings/DRW-0015.md` | exit 2；只剩 `E_DECISION_MISSING` + `E_AC_UNREACHABLE` |
| 同命令 `--no-strict` | exit 2；只剩 `E_DECISION_MISSING` |
| `{python} -m codist.drawing audit --no-strict drawings/DRW-0015.md --root .` | **pass，0 findings** |
| `{python} -m codist.drawing check --stage full --no-strict drawings/DRW-0015.md` | exit 2；`E_DECISION_MISSING` + `E_CONFIRMATION_MISSING`，未注册 |
| `--stage full`（strict，无 confirmation） | 未注册；`E_CONFIRMATION_MISSING` 为预期，另有 `E_DECISION_MISSING` 与 `E_AC_UNREACHABLE` |

`--stage full` 没有写入 `drawing.validated`，所以副本账本仍 183，没有 seq。**不把“未运行成功”
写成“已运行成功”**；也不把 `E_CONFIRMATION_MISSING` 当成图内容失败。

## 5 干跑缺口与处置

| # | 缺口 | 处置 |
|---|---|---|
| 1 | 5 个新模块与测试未交付 | 随 T01–T07 施工交付；本图不执行、不注册为已交付 |
| 2 | 既有模块的 M5 承接 | 随 T05/T06/T07 按 `handover[]` 接续；新行为由施工轮收据证明 |
| 3 | AC-49 严格门不可达 | 随 T01 交付 `src/codist/next.py` 后消除；本图不写 stub、不改 AC |
| 4 | PRD rev21 首图评审记录缺失 | 交督导补正式评审记录/裁决注册路径；本图不伪造 |
| 5 | 本图未注册 | 督导复核候选、代签并注册；本图不写真实账本 |
| 6 | codex r1 P1=7 / r2 P1=5 / r3 P1=2 / r4 P1=1 | 逐轮修复；r4 唯一 P1 是职责合同，待督导裁决；未返回不作为通过 |
| 7 | T08 集成命令未执行 | 随 T08 在临时副本执行并生成收据；不把计划写成已跑 |
| 8 | full 演练前置缺口 | 与第 3、4 项一并交督导；本图只在副本做结构演练，不注册 |

## 6 codex 评审

### 6.1 轮次

| 轮 | 命令 | P0/P1/P2 | 结论 |
|---|---|---|---|
| r1 | `Get-Content dispatch/M5/D1/codex-task.md -Raw -Encoding UTF8 \| codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/M5/D1/codex-r1.md -` | 0 / 7 / 2 | CHANGES_REQUESTED |
| r2 | 同上，`-o dispatch/M5/D1/codex-r2.md` | 0 / 5 / 1 | CHANGES_REQUESTED |
| r3 | 同上，`-o dispatch/M5/D1/codex-r3.md` | 0 / 2 / 1 | CHANGES_REQUESTED |
| r4 | 同上，`-o dispatch/M5/D1/codex-r4.md` | 0 / 1 / 1 | BLOCKED |

### 6.2 r1 的 P1 处置

| 编号 | 处置 |
|---|---|
| P1-1 forbidden 含 src/tests | **已修**：从 `forbidden` 移除 `src/**`、`tests/**`；本轮“只出图”边界留在派工单/报告 |
| P1-2 同模块双任务属主 | **已拆**：T01 只 `next`，T02 只 `next_model`；T03 只 `bootstrap`，T04 只 `__main__`。但“纯函数判定在 next_model”与派工单的 T01/T02 双模块要求冲突，见 §2.1/P1-1，待督导裁决 |
| P1-3 modified 形状 | **已修**：删除全部 `declarations.modified`；不写未知行区间，既有模块改动由 deliverables/模块声明表达 |
| P1-4 PRD 摘要算法 | **已修**：T05 X-01 改为 `prd_digest(requirements, acceptance)=1fd5189e…`，明确不是 `prd_hash` |
| P1-5 幂等测试悬空 | **已修**：增加 `tests/test_prd_confirm_idempotent.py`、D-06、created 与 X-03（C-04） |
| P1-6 AC-131 下限 | **已修**：T07 增加 C-05 `tests.test_impact_affected_lower_bound`、C-06 `codist.impact check`、D-07、X-03/X-04；W-15/W-16 接 affected_floor 与 check 消费者，漏项退 2、相等/加宽接受 |
| P1-7 统一入口错误码 | **已修**：T04 增加 C-05 `tests.test_cli_errors`、D-07、X-03；未知子命令/缺参数退 2，干净环境安装等价 |


### 6.3 r2/r3/r4 的 P1 处置

| 轮/编号 | 处置 |
|---|---|
| r2 P1-2 测试属主 | **已修**：改名为 `tests/test_next_model_preflight*.py`，同步 step/deliverable/created |
| r2 P1-3 pyproject 写权 | **已修**：T04 `declarations.writes: ["pyproject.toml"]` |
| r2 P1-4 AC-131 消费者 | **已修**：T07 增加 D-01 `impact check` 分支、W-15/W-16、C-05/C-06、D-08 坏夹具 |
| r2 P1-5 安装隔离 | **已修**：C-04/D-05/X-04 绑定清 PYTHONPATH、离开仓库根、输出/退出码比较 |
| r2 P2-1 T08 上下文 | **已修**：init 独立空目录；其余 e2e/门禁/plan --write 用完整临时副本；must_not 禁止真实仓写盘 |
| r3 P1-2 旧 W-15 | **已修**：W-15 改为 `impact#check → impact_prd#affected_floor`，负例绑定 `tests/fixtures/impact/lower-bound-bad` |
| r4 P1-1 职责合同 | **未关闭，BLOCKED**：派工单要求 T01 同时拥有 `next`/`next_model` 且纯函数在 next_model；单一模块属主与 AC/DAG 同时不变时，图内没有合法解除路径。候选 §3 明标待督导裁决，未恢复双属主 |
| r4 P2-2 W-15 同步 | **已修**：见上；r4 的 P1-2 已判“关闭，限施工合同层面” |

### 6.4 r1 的 P2 处置

| 编号 | 处置 |
|---|---|
| P2-1 T08 上下文 | **已修**：T08 增加 `tests/test_m5_progress.py` 交付物；步骤/`must_not` 明确 init 用空目录、其余用完整临时副本、`plan --write` 只在副本 |
| P2-2 干跑引用 report | **已修**：干跑改为“不预填成功 seq；实际失败/阻塞结果写 report” |

## 7 待督导裁决

1. **待督导签名（drawing_hash 前 8 位 `2b5041d9`）**：候选不写 `confirmation`；督导复核后
   在真实仓库签名并跑 `--stage full`。
2. **PRD rev21 首图评审记录**：补 `reviews/PRD-0001.rev21.review.json`，或在注册路径上明确
   该首图评审的承接方式；不得倒填时间或伪造独立抽取。
3. **AC-49 与注册顺序**：`src/codist/next.py` 未实现前严格门不会绿；需决定是否允许 T01 的
   真实实现与图纸同轮落地，或调整门禁契约。不得写 stub、关 strict、改 AC。
4. **T01/T02 的模块属主收窄**：本图按“单一模块属主”把 `next_model` 归 T02、`next` 归 T01；
   若督导要求严格照派工表让 T01 同时拥有 `next_model`，需要先解决 ownership 的模块归并冲突。

## 8 边界自检

- 真实 `ledger/` 未写：183 条；无 `git add/commit`；未注册；未跑真实仓 `claims init --write`。
- 只写 `dispatch/M5/D1/**` 与 `dispatch/DRW-0015/dry-run.md`；没有改 `prd/**`、`arch/**`、
  `drawings/**`、`src/**`、`tests/**`、`reqdiscuss/**`、`reviews/**`、`arch/impacts/**`。
- 没有重跑 `closure check`，没有碰 13 张已注册图与其收据。
- 机器字段/文件名 ASCII；本文件是中文 UTF-8 + LF；未写机器绝对路径。
