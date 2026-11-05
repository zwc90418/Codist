# A4 阻塞：PRD rev19 首图评审记录（REQ-78/79/80/81）不可事后补出

> 结论：**图纸本身已清零，但注册被一条 M4 前置缺口挡住**；`--stage list` / `--stage full`
> 在临时副本里都只剩 1 条 `E_DECISION_MISSING /prd`。本文件说清对象、规则、证据与
> 需要督导/operator 做的决定。**没有**改判据、没有伪造记录、没有写真实账本。

## 1 对象

| 项 | 值 |
|---|---|
| 候选 | `dispatch/M4/A4/DRW-0014.candidate.md`（`codist/drawing@6`，DRW-0014 rev1，M4） |
| drawing_hash | 见候选 `confirmation.drawing_hash`（`dispatch/M4/A4/report.md` 记最终值） |
| 阻塞 finding | `E_DECISION_MISSING /prd`（`prd_revision.review_gate`） |
| 缺失对象 | `reviews/PRD-0001.rev19.review.json`（PRD rev19 的独立评审记录） |
| 影响 | DRW-0014 无法注册 → M4 的 12 条 REQ / 17 条 AC 没有已注册图纸承载 |

## 2 规则（三条，逐条可核）

1. **首图评审门**：`prd_revision.review_gate`（`src/codist/prd_revision.py:753`）规定：
   候选图自己未注册、且**没有任何已注册图**钉住 `prd{id,rev}` 时，必须有
   `reviews/<PRD>.rev<n>.review.json`，否则 `E_DECISION_MISSING` / 拒绝注册。
   PRD-0001 rev19（seq 169）注册后还没有任何图钉它，DRW-0014 是第一张。
2. **复核时点必须早于注册**：该记录经 `checklist.review_record_capabilities` 委托
   `prd_consistency.independent_extraction_issues`，对已注册版本要求
   `blind_extraction.at` **早于** `prd_registered.at`（REQ-81 / AC-100）。
   rev19 的注册时刻是 `2026-11-05T23:50+08:00`；现在是 `2026-11-06`。
3. **不追溯边界按“已注册图”判，不按引入规则的生效点判**：A2 的设计把“生效点”
   定义成账本里第一条 `payload.schema == "codist/arch@3"` 的 `arch.registered`
   （seq 171，`arch_impact.adoption_seq`）。rev19 的 seq **169 < 171**，即 rev19
   是在这条规则生效**之前**注册的；但 `review_gate` 用的是“有没有已注册图钉它”，
   而不是生效点，所以 rev19 仍被追溯要求一份事后无法合法产生的记录。

## 3 证据

```text
# 临时副本（真实仓库不动）
py -m codist.drawing check --stage list drawings/DRW-0014.md
[exit] 2
E_DECISION_MISSING /prd: REQ-78/79/80/81：PRD-0001 rev19 还没有任何已注册图钉它，
但没有独立评审记录 reviews/PRD-0001.rev19.review.json；缺记录不得注册

py -m codist.drawing check --stage full drawings/DRW-0014.md
[exit] 2
（同一条；确认/pin/模块/层/入口/wiring/声明/追溯/AC 执行/自证/属主/干跑全部 0）
```

- 副本 12 张存量图 `--stage list` 全 0；副本账本 172（未注册成功，没有 +1）。
- 真实账本 172（**写本文件时**；之后督导注册到 173，见 §8）；真实仓库未提交。
- 完整日志：`dispatch/M4/A4/logs/rehearse-*.txt`、`dispatch/M4/A4/logs/01-stage-list-real.txt`。

## 4 为什么不能由 A4 自行合规地补

- 该记录的四段（`atomicity` / `architecture` / `capabilities` / `blind_extraction`）
  是 **PRD 语义评审**的结论，不是图纸任务能自证的内容；A2 只落了
  `reviews/PRD-0001.rev19.placeholder.json`（REQ-100 的占位），并未做 REQ-78/79/80/81
  的评审。
- `blind_extraction.at` 必须早于 rev19 的注册时刻。本轮已是 `2026-11-06`，任何
  此刻写下的 `at` 都是倒填；`reviewer.read_prd` / `read_first_extraction` 也必须
  声明为 `false` 才算独立——把没做过的复核写成做过，属于伪造声明（工单 §0.6 明确禁止）。
- 改 `prd_revision.review_gate` 去豁免 rev19 是**改判据**，超出 worker 权限
  （AGENTS.md「worker 只申请，不自裁」）。

## 5 需要决定的三条路径（建议选 A）

| 选项 | 动作 | 代价 | 备注 |
|---|---|---|---|
| **A（建议）** | 在 `prd_revision.review_gate` 上补“生效点之前注册的 PRD 版本不追溯”条件：`prd_registered.at/seq` 早于 `arch_impact.adoption_seq` 的版本按 legacy 处理（与 REQ-37 的“不追溯”、A2 设计 §5「生效点」一致） | 一处判据 + 一组正反例测试（A3/A2 范围，0 事件） | 只豁免 **rev19 这一个历史注册**；rev20 及以后仍需评审记录；不放宽任何未来门 |
| B | 允许“迟到评审”：给 `blind_extraction` 增加显式 `late`/`waived_by` + operator `capability_ref`，只对 operator 授权开放 | 判定 + 事件/记录形状 + 测试；需 operator 授权 | 比 A 宽松，影响未来语义，须 R12 版本化 |
| C | 把 PRD 升到 rev20，在注册**之前**完成评审记录 | 改 PRD = 新 ARCH pin + 计划重确认 + 全链重跑（operator 明确保留，本轮未授权） | 成本最高；operator-auth §3 把“改 PRD”列在授权范围外 |

**推荐 A**：它只恢复 REQ-37 已经写明的“不追溯”，不降低任何未来门；而且 rev19 的
seq（169）与生效点（171）是账本里可复核的硬事实。

## 6 解除后督导的注册步骤（A 生效后逐条可复跑）

```powershell
cd F:\codist
$env:PYTHONPATH = (Resolve-Path .).Path + '\src'
# 1) 占位（本图候选 hash 必须与最终候选一致）
Copy-Item dispatch/M4/A4/registration/reviews/DRW-0014.rev1.placeholder.json reviews/ -Force
# 2) 候选提升
Copy-Item dispatch/M4/A4/DRW-0014.candidate.md drawings/DRW-0014.md -Force
# 3) 注册前校验（副本演练 0 后，真实仓库再跑）
py -3 -m codist.drawing check --stage list drawings/DRW-0014.md   # 期望 0
py -3 -m codist.drawing check --stage full drawings/DRW-0014.md   # 期望 0，写 drawing.validated（+1）
# 4) 注册后同步债务（否则 AC-123 的 verify 会红）
#    reviews/REVIEW-DEBT.json 增 DRW-0014 rev1 一条（owner=supervisor, due=2026-12-31）
#    tests/test_review_debt.py 的“12 张图”计数改成 13
py -3 -m unittest tests.test_review_debt
py -3 -m unittest tests.test_artifact_review
```

## 7 已交付但**不**因阻塞而作废的部分

- `dispatch/M4/A4/DRW-0014.candidate.md`：除上面这一条外全 0（pin rev4 三方一致、22 个模块
  都是 ARCH rev4 子集、24 条 wiring 可解析、13 个入口的 e2e 与 T08 步骤对齐、17 条 AC 逐条
  绑到 steps、声明用 materialized 如实登记 A2 交付）。
- `tests/test_artifact_review.py`（13 例，`unittest` 0）：AC-91 的 verify 目标。
- `dispatch/M4/A4/registration/reviews/DRW-0014.rev1.placeholder.json`：注册前置占位。
- `dispatch/DRW-0014/dry-run.md`：干跑记录（缺口逐条处置）。
- `dispatch/M4/A4/codex-task.md` / `codex.md`：只读评审任务与结论。

## 8 解除记录（督导裁决：占位感知的过渡豁免）

督导裁决选 A，并收窄成“占位感知的过渡豁免”。**该实现已在工作树里**（督导并发会话写入
`src/codist/prd_revision.py`），本轮 worker 只做**逐条核验、补收据、复评**，没有重写同一段
代码，也没有改判据方向。逐条对照：

| 裁决条件 | 实现（`prd_revision.py`） | 核验 |
|---|---|---|
| 1) `prd.registered` seq **早于** `arch_impact.adoption_seq(events)` | `_m4_placeholder_waiver`：`seq >= adoption` → 不放行；`adoption is None` → 不放行 | rev19 seq 169 < 171；`rev20` 用例仍拒 |
| 2) 占位存在、`schema=codist/placeholder@1`、`kind/id/rev` 匹配、`hash == 事件 prd_hash` | 逐项比较；`artifact.hash` 对事件里的 `prd_hash` | 缺占位/哈希不符各自仍报 `E_DECISION_MISSING` |
| 账本读不到 → 不放行 | `Ledger(...).verified_events()` 抛错 → `return False` | fail-closed |
| 只在 `if not path.is_file():` 处生效 | `review_gate` 的该分支内调用 | 不影响 PRD 注册门、里程碑占位门、图纸占位门 |
| rev20 及以后仍必须有正式评审 | 只有 seq < adoption 才可能放行 | `test_post_adoption_placeholder_does_not_waive` |
| 债务仍在 | `reviews/REVIEW-DEBT.json` 的 `PRD-0001 rev19` 行（status=placeholder, owner=supervisor, due=2026-12-31） | 只读核对 |

**这是有边界的过渡豁免，不是放宽未来门**：它只覆盖“规则生效点之前注册、且只剩占位”的
PRD 版本（当前只有 rev19），并用该版注册事件的 `prd_hash` 钉死；adoption 之后的版本、
哈希不符、账本不可读都保持原判。M5 仍需为 rev19 补正式评审记录（债务已登记）。

**收据**：

- `logs/08-waiver-test.txt`：`tests.test_prd_review_waiver` 4 例 OK（放行 / 缺占位拒 /
  哈希不符拒 / post-adoption 仍拒）。
- `logs/09-rehearse-waiver.txt`：当前工作树副本（已注册态）`--stage list` / `--stage full`
  都 0，副本账本 173 → 173（幂等重放不新增事件）。
- `logs/10-rehearse-from-172.txt`：**172 基线重建副本**（账本与 registry 取 `git HEAD`）：
  `--stage list` 0、`--stage full` 0、副本账本 **172 → 173**、最后事件
  `drawing.validated seq=173 drawing_hash=16f0e1f9…`、`ledger verify --full` 0、
  12 张旧图 12 × 0。
- `logs/11-codex-round3.txt` + `codex.md`：第 3 轮只读复评（把这次 `prd_revision.py`
  的 diff 列为复核点）。

**账本口径的差异（必须说清）**：裁决书写“真实账本仍 172”，但收到裁决时督导的并发注册
**已经**写入 seq 173（`drawing.validated DRW-0014 rev1`）。worker 不回退、不改写真实账本；
`logs/10` 是在 `%TEMP%` 副本里用 `git HEAD`（172 条）重建基线后跑的“172 → 173”路径，
不是真实账本回退。

**解除后仍需督导/A5 收尾的注册副作用**（不是本图缺陷）：

1. `codist.plan --check` 退 2（`E_PROGRESS_STALE`）：需要
   `py -3 -m codist.plan --write` 重生成 `docs/PROGRESS.md`。
2. `tests/test_review_debt.py` 的“12 张图”计数需要 12 → 13（03:47 已由督导改）。
3. `tests/test_owner_handover.py` 的 `six_shared_modules_resolve_to_0002` 需要按
   DRW-0014 的 `handover[]` 更新期望（6 个模块的属主现在解析到 0014）。
4. `tests/test_review_record.py::test_real_root_with_real_record_has_zero_findings`
   在注册后多 1 条机器失败，需要随 (1)(2) 一起复核。
5. 一份完整跑（`logs/03-full-suite-post-register.txt`）此时是 2035 例 / 8 失败，
   全部由上面 1–4 的注册副作用引起；worker 在注册前的跑是 2031 例 / 0 失败。
