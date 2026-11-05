# A4 施工报告：M4 图纸 DRW-0014（`codist/drawing@6`，pin ARCH rev4）

> 施工会话（worker）→ 督导。基线：`main`、真实账本 **172**、PRD rev19、ARCH rev4（seq 171）、
> plan rev10（seq 172）。
> **未提交 Git、未写真实账本、未改已注册产物**（`prd/**`、`drawings/**`、`arch/**`、
> `docs/plan.milestones.json`、`docs/MILESTONES.draft.md` 字节未动；`closure check` 未跑；
> 三组一次性夹具未碰）。
>
> **结论（分两段，时间上重叠）：**
> 1. **worker 轮**：候选除一条 M4 前置缺口外全 0 —— `E_DECISION_MISSING /prd`
>    （PRD rev19 首图评审记录，事后无法合规补出，见 `blocked.md`）；codex 两轮
>    **P0=0 / P1=0**（首轮 2 条 P2 已处置、次轮 0）。
> 2. **督导并发解除并注册、随后收口 M4**：督导在 A4 会话进行中给
>    `prd_revision.review_gate` 加了“adoption 之前注册的 PRD 版本可用匹配占位替代”的
>    过渡路径（`_m4_placeholder_waiver` + `tests/test_prd_review_waiver.py`），把本候选
>    **逐字节**提升为 `drawings/DRW-0014.md` 并注册：`drawing.validated` seq **173**，
>    `drawing_hash = 16f0e1f9…`；随后又写 `milestone.closed M4`（seq **174**）。
>    **注册与收口都是督导做的，不是 worker**；worker 未写账本、未改 `drawings/**`。
>
> 注册后 `codist.drawing check --stage list drawings/DRW-0014.md` = 0。注册的副作用
> （`plan --check` 的 `E_PROGRESS_STALE` 与 3 个“按 12 张图写死”的测试）已由督导收尾，
> 收尾后全量 **2035 例 / 0 失败**（§5.1）。

## 1 交付物

| # | 文件 | 状态 | 验收 |
|---|---|---|---|
| 1 | `dispatch/M4/A4/DRW-0014.candidate.md` | 已交（候选，未注册） | 真实仓库 `--stage list` exit 2：只剩 `E_DECISION_MISSING` + `E_PLACEHOLDER_MISSING`（后者是注册前置，占位已备好）；副本补占位后只剩 1 条 |
| 2 | `tests/test_artifact_review.py` | 已交 | 13 例，`py -3 -m unittest tests.test_artifact_review` = 0 |
| 3 | `dispatch/M4/A4/logs/*.txt` | 已交 | 7 份：stage list、AC-91、全量、12 张旧图、副本演练、codex 两轮 |
| 4 | `dispatch/M4/A4/codex-task.md` / `codex.md` | 已交（结论见 §7） | P0/P1 见 §7 |
| 5 | `dispatch/M4/A4/blocked.md` | 已交 | 对象/规则/证据/三条路径 |
| 6 | `dispatch/DRW-0014/dry-run.md` | 已交 | 缺口 6 条逐条处置，含阻塞项 |
| 7 | `dispatch/M4/A4/registration/reviews/DRW-0014.rev1.placeholder.json` | 已交 | 注册前置占位（hash 与候选一致） |
| 8 | `dispatch/M4/A4/tools/*.py` | 已交 | `build_candidate.py` / `make_placeholder.py` / `rehearse.py` / 两个只读探针 |

## 2 图纸结构（逐项核对）

- `schema: codist/drawing@6`、`revision: 1`、`milestone: "M4"`、`entry: "T01"`。
- `prd{PRD-0001,19,8cca728b…}`；`architecture.arch{ARCH-0001,4,14a5004f…}`
  （与 `arch.registered` rev4 事件、`arch/REGISTRY.json` 三方一致；副本 full 的确认检查也 0）。
- `scope.req_refs` = REQ-72、91…101（12 条）；`scope.ac_refs` = AC-91、110…125（17 条）。
- `architecture.modules[]` = 22 个源码模块，`id`/`layer` 全在 ARCH rev4 的声明集合里；
  `drawing_arch_pin` 是唯一例外（ARCH rev4 未登记，见 §4.2）。
- `architecture.entrypoints[]` = 13 个 CLI 面（`arch rebuild/check`、`impact status`、
  `review_placeholder show`、`review_debt check`、`milestones check`、`plan --check`、
  `prd_revision scan`、`claims check --strict`、`sources check`、`ledger verify --full`、
  `drawing check --stage list`、`prd check`）；`resolution_by` 由
  `entry_authority.ordered_owners` 按链上首次触达顺序生成，不是手写。
- `architecture.wiring[]` = 37 条，`from/to` 都是入口或本图 authority 符号；每条有
  `e2e`（真跑）与 `negative`（断言该失败模式的测试，不是用法错）。
- `handover[]` = 17 条，把被别的已注册图声明过的模块收归本图（有 `capability_ref`）。
- `confirmation{by:"supervisor", at:"2026-11-06T03:40:00+08:00", capability_ref:…,
  drawing_hash:<候选重算值>}`；**没有 `reason`**（drawing@6 的键闭集，见 §4.1）。
- 8 个任务：T01–T05、T07 是 `baseline`；T06 是 `build`（AC-91 的新测试）；T08 是
  `integration`（13 条门禁 + 全量 discover）。依赖链 T01→…→T08，`entry=T01` 唯一无依赖。

## 3 AC / REQ 覆盖（17 / 12）

| 任务 | REQ | AC | 关键步骤 |
|---|---|---|---|
| T01 | 95, 96 | AC-114/115/116 | `test_arch_confirmation` / `test_arch_rollback` / `test_arch_snapshot` / `arch rebuild` / `arch check` |
| T02 | 92, 93, 94 | AC-111/112/113 | `test_arch_selection` / `test_arch_build_buy` / `test_arch_layers_declared` / `arch check` 候选 |
| T03 | 91, 99 | AC-110/121 | `test_milestone_arch_gate` / `test_milestone_scale` / `milestones check` / `plan --check` |
| T04 | 97 | AC-117/118 | `test_arch_impact` / `test_arch_impact_diff` / `impact status` |
| T05 | 98 | AC-119/120 | `test_arch_impact_gate` / `test_arch_unblock` / `test_impact_matrix` / `impact status` |
| T06 | 72, 100 | AC-91/122/123 | `test_artifact_review` / `test_review_placeholder` / `test_review_debt` / `review_placeholder show` / `review_debt check` |
| T07 | 101 | AC-124/125 | `test_arch_schema_versions` / `test_impact_matrix` |
| T08 | 101 | AC-125（覆盖性复跑） | 13 条门禁 + `unittest discover` |

- 每条 machine 断言都绑本任务真实 `steps[].run.id`（`C-xx`）；`done_when.evidence` 列全部
  `C-xx`。`X-xx` 是断言编号，不是 run 编号，所以不在 evidence 里。
- AC-125 的主证明在 T07；T08 只复跑矩阵作为收口（`must_not` 禁止写成新增认领）。

## 4 与派工单的差异（逐条可核）

### 4.1 `confirmation.reason` 不进机器块

`drawing@6` 的 `confirmation` 是键闭集 `{by,at,drawing_hash,capability_ref}`
（`drawing_schema.check_structure` 对 `reason` 报 `E_FIELD_UNKNOWN`）；`reason` 是
`arch@3` 的字段。本图把代签理由写在 `capability_ref` 的授权串、正文与报告，
**没有**改检查器去接受它。

### 4.2 `drawing_arch_pin.py` 不在 `architecture.modules[]`

T05 的真实交付物，但 ARCH rev4 的 `modules[]`（77 个）没有它；图纸声明它会报
`E_ARCH_MODULE_UNKNOWN`。本图不伪造模块归属、不改 ARCH，把它作为 **ARCH 缺口**写进正文
§2 与 §4，交 M5 / ARCH rev5 处理。

### 4.3 注册前置：PRD rev19 首图评审记录（**由督导裁决解除**）

worker 轮的阻塞：`prd_revision.review_gate` 要求 `reviews/PRD-0001.rev19.review.json`，
而 REQ-81 要求它的 `blind_extraction.at` 早于 rev19 的注册时刻（2026-11-05T23:50+08:00），
事后无法合规补出（详见 `blocked.md` §1–§5）。

督导裁决：选 A，但收窄成**占位感知的过渡豁免**——只在
`review_gate` 的 `if not path.is_file():` 分支里，**同时**满足下列条件才放行：

1. 该 PRD revision 的 `prd.registered` seq 早于 `arch_impact.adoption_seq(events)`；
2. `reviews/<PRD>.rev<n>.placeholder.json` 存在，`schema=codist/placeholder@1`，
   `artifact.kind=prd`、`id/rev` 匹配，`artifact.hash` 等于该 rev 在 `prd.registered`
   事件里的 `prd_hash`。

否则保持 `E_DECISION_MISSING`；账本读不到 → 不放行；adoption 之后的版本（rev20+）仍必须
有正式评审记录。M5 仍需补 rev19 的正式评审（`REVIEW-DEBT.json` 的 PRD 行仍在）。
实现与逐条核验见 `blocked.md` §8；收据 `logs/08`（4 例）、`logs/09`（现树副本）、
`logs/10`（**172 基线重建副本**：list 0 / full 0 / 172→173 / seq 173 / verify 0 /
12 张旧图 0）。

### 4.4 注册后 AC-123 会先红

`reviews/REVIEW-DEBT.json` 还没有 DRW-0014；`tests/test_review_debt.py` 断言“12 张图”。
注册 DRW-0014 后必须同步：债务清单 +1 条、计数 12 → 13。本图**不改** A2 的测试
（工单 §0.3），把它写成注册动作。督导已在 03:47 改计数；DRW-0014 的债务行也已加。

### 4.5 T08 多一条 `unittest discover`

派工单只列门禁命令；本图把“整轮离线可复跑”（ROADMAP 判据 6）写成真实 step，
避免集成任务只跑几条 CLI。

## 5 实跑证据（逐条可复跑）

drawing_hash = `16f0e1f93447ecc9579ea9bbad3e6e34c1e55f912e02494cc2d8d9210bb7d9c6`（`confirmation.drawing_hash` 重算值；占位按它生成）。

**worker 轮（注册前；真实账本 172）**

```
$ py -3 -m unittest tests.test_artifact_review
Ran 13 tests ... OK            exit=0        logs/02-ac91-test.txt

$ py -3 -m unittest discover -s tests -t .
Ran 2031 tests in 169.083s
OK                             exit=0        （注册前一次；日志已被注册后的复跑覆盖，见下）

$ py -3 -m codist.drawing check --stage list dispatch/M4/A4/DRW-0014.candidate.md
E_DECISION_MISSING /prd: … PRD-0001 rev19 … 但没有独立评审记录 …
E_PLACEHOLDER_MISSING /: DRW-0014 rev1 既没有占位…也没有评审记录…
exit=2                                        logs/01-stage-list-real.txt

# 12 张已注册图 --stage list：12 × exit=0
                                              logs/04-old-drawings-real.txt

# 副本演练（真实仓库不动；worker 轮账本仍是 172，没有 +1）
[--stage list]  exit=2  E_DECISION_MISSING /prd（仅此一条）
[--stage full]  exit=2  E_DECISION_MISSING /prd（仅此一条；确认/pin/模块/层/…全 0）
# 12 张存量图在副本里 12 × exit=0
                                              logs/05-rehearse.txt
```

**督导并发注册后（只读观察；不是 worker 的动作）**

```
$ py -3 -m codist.drawing check --stage list drawings/DRW-0014.md
pass                           exit=0
$ (Get-Content ledger/current.jsonl | Measure-Object -Line).Lines
173                            （seq 173 = drawing.validated DRW-0014 rev1）
$ py -3 -m codist.plan --check
E_PROGRESS_STALE: docs/PROGRESS.md 与派生结果不一致；跑 --write 重新生成   exit=2
$ py -3 -m unittest discover -s tests -t .
Ran 2035 tests in 138.640s / FAILED (failures=8)
                               logs/03-full-suite-post-register.txt
```

`--stage full` 在 worker 轮被 PRD rev19 评审门挡住，所以副本账本没有 +1；督导用
“adoption 之前的 PRD 版本可用匹配占位替代”的过渡路径解除后注册，账本 172 → **173**。

**172 基线重建副本（`logs/10-rehearse-from-172.txt`）**：把副本的账本/registry 回退到
`git HEAD`（172 条），保留工作树的豁免实现，再按裁决路径跑一遍：

```
# tmp ledger before=172（git HEAD 基线）
[--stage list]  exit=0  pass
[--stage full]  exit=0  pass
# tmp ledger after=173
# 注册后 ledger verify --full exit=0
# last event: type=drawing.validated seq=173 drawing_id=DRW-0014
#             drawing_hash=16f0e1f9…
# 存量图 12 张 --stage list：12 × exit=0
```

注意：真实账本此刻已是 **174**（督导注册 seq 173 + `milestone.closed M4` seq 174），
不是裁决书写的 172；worker 不回退真实账本，只用副本重建 172 基线来复现
“172 → 173”的注册路径。`logs/09` 则是在**当前树副本**（173 基线）上复跑，验证注册后
`--stage list` / `--stage full` 都是 0（幂等重放不新增事件）。

## 5.1 注册后那 8 条失败（督导/A5 收尾，逐条有落点）

全部是“仓库从 12 张图变成 13 张图”的派生副作用，不是图纸判据缺陷。下表是
**2026-11-06T03:52+08:00** 的只读快照；督导随后已完成收尾（`plan --write` 后
`plan --check` = 0，`tests/test_owner_handover.py`、`tests/test_review_debt.py`、
`tests/test_review_record.py` 已更新）；收尾后的完整跑是 **2035 例 / 0 失败**，见 `logs/12-full-suite-after-cleanup.txt`：

| 失败 | 原因 | 收尾 |
|---|---|---|
| `test_cli_exit.test_clean_copy_commands_succeed`、`test_contract_e2e.test_plan_check_is_green`、`test_install_clean_env.*`（4 条） | `docs/PROGRESS.md` 未按新图/新任务重生成，`plan --check` 报 `E_PROGRESS_STALE` | `py -3 -m codist.plan --write` 后复跑 |
| `test_review_debt.test_real_debt_enumerates_every_drawing` | 测试写死 12 张图 | 12 → 13（债务清单已由督导加到 13 张图 + 15 条） |
| `test_owner_handover.test_six_shared_modules_resolve_to_0002` ×2 | DRW-0014 的 `handover[]` 收归了 6 个模块，属主不再解析到 0002 | 按 0014 的移交更新期望 |
| `test_review_record.test_real_root_with_real_record_has_zero_findings` | 注册后机器失败从 0 变 1 | 随 `plan --write` 与债务计数一起复核 |

## 6 AC-91 的测试（本轮唯一新建）

`tests/test_artifact_review.py`（13 例）：

1. **覆盖**：账本里每类制品的最新已注册版本（12 图 + PRD + 里程碑 + ARCH）必须有
   `reviews/<id>.rev<n>.md` / 合法占位 / 债务行三者之一；占位与债务可枚举 owner/due。
2. **人读记录**：`reviews/*.rev*.md` 每份必须首行说明是评审记录、带机器命令/退出码痕迹、
   带逐条意见（表格或 P0/P1），并点名制品 id。
3. **PRD 每版 operator 确认**：19 条 `prd.registered` 的 `confirmed_by == "operator"` 且
   `confirmed_at` 带时区；正文机器块 `confirmation.by` 也是 operator。
4. **四个注册门**：PRD / 里程碑 / 图纸 / ARCH 四个门都调
   `review_placeholder.require_record`；缺记录报 `E_PLACEHOLDER_MISSING`，补占位后放行
   （PRD 门需要生效点，测试用 `design_chain_support.append_arch` 造）。
5. **变异**：把三类证据来源抽空后，所有已注册版本都会被点名——证明覆盖不是写死的。

与 AC-122（`test_review_placeholder`）的分工：AC-122 判占位形状与提示词模板，
AC-91 判“制品有没有评审证据、四个门是否都真的挡”。

## 7 codex 只读评审

命令：`Get-Content dispatch/M4/A4/codex-task.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra
-c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/M4/A4/codex.md -`

| 轮 | P0 | P1 | P2 | 处置 |
|---|---|---|---|---|
| 1（全量对抗） | 0 | 0 | 2 | 见 §7.1；两处都已改图并复跑 |
| 2（增量复评） | 0 | 0 | 0 | 只核 P2 处置与 `drawing_hash`；结论见 `codex-round2.md` |
| 3（过渡豁免复评） | 0 | 0 | 0 | 把 `prd_revision.py` 的 waiver diff 列为复核点；`waiver-ok`（§7.3） |
| 4（最终收口） | 0 | 0 | 0 | 只对 rev19 生效 / fail-closed / 17 AC + 12 REQ 仍全；`final-ok`（§7.4） |

### 7.1 第 1 轮两条 P2 的处置

| # | codex 结论 | 处置 | 落点 |
|---|---|---|---|
| P2-1 | W-12 的 negative 跑的是只查码表的 `test_drawing_codes_have_fix`，没经过 `drawing#check_file`，证明不了入口断线 | W-12/W-33 的 `negative` 改成真实坏图反例（`capability-trace/bad/drawings/DRW-9001.md`，`--stage list`，`expect_exit: 2`），并同步 `negative_case` | 候选 `/architecture/wiring/W-12`、`W-33` |
| P2-2 | `ceilings.method_lines=80` 与实测不符（`drawing.main` 205 行、`impact.main` 173 行） | `method_lines` 提到 **220**（实测最长 205）；`file_lines` 2000 覆盖最长文件 1848；探针 `tools/measure_ceilings.py` 可复跑 | 候选 `/architecture/ceilings` |

### 7.2 复评注意

- 改图后重算 `confirmation.drawing_hash`（`16f0e1f9…`），并重新生成占位；副本 `--stage list`
  / `--stage full` 仍只剩 PRD rev19 评审门那一条。
- codex 第 1、2 轮都确认 `blocked.md` 的阻塞成立（`blocked-confirmed`），不把它当图纸缺陷。

### 7.3 第 3 轮：过渡豁免的边界复核（`waiver-ok`）

任务书：`dispatch/M4/A4/codex-task-round3.md`；结论文件 `codex.md`，收据
`logs/11-codex-round3.txt`。codex 逐条核了七项，全部通过：

1. `_m4_placeholder_waiver` 逐条符合裁决：账本异常/无 adoption → `False`；`seq >= adoption`
   → `False`；`schema` / `kind` / `id` / `rev` / `hash` 逐项校验；调用只在缺正式记录的
   分支内。
2. 四个测试都真的走 `prd_revision.review_gate`，断言的码是 `E_DECISION_MISSING`。
3. 边界可核：rev19 seq 169 < adoption 171；rev20 用例在 adoption 之后追加，仍拒绝。
4. 三份收据（`logs/08` / `09` / `10`）与报告、`blocked.md` 一致。
5. 没有越界：只影响首图评审门，PRD 注册门/里程碑占位门/图纸占位门仍是各自独立判定。
6. `drawings/DRW-0014.md` 与候选 SHA256 都是 `08bf7224…`；17 AC / 12 REQ 原样；
   `--stage list` = 0。
7. 账本口径诚实：真实账本 173（随后督导收口 M4，seq 174）；`logs/10` 是从 `git HEAD`
   的 172 在副本重建的“172 → 173”演练，没有声称真实账本仍是 172。

### 7.4 第 4 轮：最终收口（`final-ok`）

任务书：`dispatch/M4/A4/codex-task-round4.md`；收据 `logs/13-codex-round4.txt`。
判据与结论：

| 判据 | 结论 |
|---|---|
| waiver 只对 rev19（pre-adoption）生效 | `seq < adoption_seq` 严格比较；rev20 用例仍 `E_DECISION_MISSING`；占位必须绑事件 `prd_hash` |
| fail-closed | 账本异常 / 无 adoption / 注册事件缺失 / 占位缺失 / schema·kind·id·rev·hash 任一不符 → `False` → 仍报 `E_DECISION_MISSING` |
| 不越界 | 只接在首图评审门；PRD 注册门 / 里程碑门 / 图纸占位门仍独立 |
| 17 AC / 12 REQ | 完整；候选与已注册图逐字节相同；`--stage list` = 0 |
| 收据一致性 | `logs/08` 4 例 OK；`logs/09` 173→173；`logs/10` 172→173、seq 173、verify 0；12 张旧图 0 |
| P0 / P1 / P2 | **0 / 0 / 0**，`final-ok` |

评审范围说明：本轮把**督导实现**的 `src/codist/prd_revision.py` diff（
`_m4_placeholder_waiver`）与 `tests/test_prd_review_waiver.py` 纳入只读复核；A4 **没有**
重复实现或修改这段判据。

## 8 未做 / 顺延

- **注册与收口**（督导，已完成）：候选提升、占位复制、`drawing check --stage full`
  （`drawing.validated` seq 173）、`milestone.closed M4`（seq 174）。
- **PRD rev19 首图评审门**：worker 报 `blocked.md`（选项 A/B/C）；督导按裁决实现
  “占位感知的过渡豁免”（`_m4_placeholder_waiver` + `test_prd_review_waiver.py`），
  M5 仍需补正式评审记录（`REVIEW-DEBT.json` 的 PRD 行仍在）。
- **注册后的 8 条测试失败**：见 §5.1；督导已收尾（`plan --write`、债务计数、
  `test_owner_handover`、`test_review_record`），收尾后全量 2035 / 0。
- **`drawing_arch_pin` 进 ARCH**：M5 / ARCH rev5 的模块登记。
- **M5 评审机器化**（`review.jsonl`、17 码、accepted）：不做。
- 新增 DSH 发送：不做。

## 9 明确声明

- **worker 侧**：未提交 Git、**未写真实账本**、未改 `drawings/**` / `prd/**` / `arch/**` /
  `docs/plan.milestones.json` / `docs/MILESTONES.draft.md`；未碰三组一次性夹具；未跑
  `closure check`；未新增事件类型；未改 A2 的 `src/**` 与其它测试；
  `tests/test_artifact_review.py` 是本轮唯一新增的测试文件（另有 `dispatch/M4/A4/**`、
  `dispatch/DRW-0014/dry-run.md` 的施工材料）。
- **并发事实**：督导在 A4 会话进行中改了 `src/codist/prd_revision.py`（占位感知过渡豁免）、
  新增 `tests/test_prd_review_waiver.py`、把候选提升为 `drawings/DRW-0014.md` 并写账本
  （seq 173）、更新 `reviews/REVIEW-DEBT.json`，随后收口 M4（seq 174）。这些**不是**
  worker 的动作；worker 对该豁免只做逐条核验、补 09/10 两份副本演练收据，并把该 diff
  纳入 codex 第 3、4 轮的只读复核范围（两轮都 `P0=0 / P1=0`）。
- 截至本报告最后一次读取：真实账本 **174**（注册 173 + 收口 174）；worker 未写、未回退。
- 全量测试：注册前 **2031 例 / 0 失败**；注册后过渡态一度 **2035 例 / 8 失败**（8 条全是
  注册派生副作用，§5.1）；督导收尾后 **2035 例 / 0 失败**（`logs/12-full-suite-after-cleanup.txt`）。
