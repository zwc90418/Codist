# DRW-0016 / T10 回执：PRD baseline 六问 + delta 档位与出口

任务：T10（AC-157 / REQ-132、AC-158 / REQ-133）。
依赖：T08（三轴 / `codist/review@2`）+ T09（输入绑定 / coverage / stale）。
证据目录：`dispatch/DRW-0016/T10/run/`；`gates.log` 每行带 `out=` 与 64 位 sha256，
由 `run/_gate.py` 按**落盘字节**重算（不从命令输出抄）。命令在 `F:\codist` 下执行，
`PYTHONPATH=src`、`PYTHONIOENCODING=utf-8`。

## 1. 逐条命令 → 退出码 → AC case

自评审共 4 轮（`T10-T11/codex-r1…r4.md`）。`01…03` 是 r1 前捕获、`*r2`/`*r3` 是
中间轮捕获；**最终证据是 `*r4`**（代码在 r1 的 6 P1/3 P2、r2 的 2 P1/2 P2、r3 的
1 P1 后修过，r4 为 0/0/0）。旧 `.out` 与日志行保留不改写，`gates.log` 有 `ANNOTATION`。

| # | 命令 | 退出 | 证据 | 对应 case |
|---|---|---|---|---|
| 01r4 | `py -m unittest tests.review_rubric.prd_baseline.probe` | **1（期望）** | `run/01r4-prd-baseline-probe.out` | AC-157/c1 的**红色收据**：失败在 `probe.py` 的 `self.fail(RECEIPT)`，文案逐字 `AssertionError: test_c1 期待六问缺一问被拒，review_rubric#prd_baseline 尚未实现，AC-157/c1`（探针先真实调用两次：缺一问被拒、六问齐全放行，再无条件 fail） |
| 02r4 | `py -m unittest tests.test_m6_review.PrdBaseline -v` | 0 | `run/02r4-prd-baseline.out` | AC-157/c1 `test_c1`（六问缺一问被拒并点名题面 id/固定码/证据要求；六问齐全放行）、c2 `test_c2`（finding 无锚点/REQ 证据被拒；答案证据不可解析也拒；判 finding 却没同码 finding 拒）、c3 `test_c3`（伪遗漏降级 P2；候选集内是真缺口；候选集从注册 coverage+PRD 快照算出来）、c4 `test_c4`（六问齐全放行；题面段是合法 `@2`，`rubric` 非对象被拒） |
| 03r4 | `py -m unittest tests.test_m6_review.PrdDelta -v` | 0 | `run/03r4-prd-delta.out` | AC-158/c1 `test_c1`（缺 diff 段拒；畸形 diff / 显式 null / 对象形式的 removed 都拒）、c2 `test_c2`（删 REQ 缺图纸/代码/ARCH 三处处置拒；图纸处置必须点名真实下游）、c3 `test_c3`（档位与账本不符拒；注册表/计划/账本读不到或投影落后均 fail-closed，且保留 payload）、c4 `test_c4`（已开工只给“改架构”拒）、c5 `test_c5`（合法 delta 放行；五档折档；写盘-读回不重排出口优先级） |

`gates.log` 三行见 `run/gates.log`；`01r4` 的 sha256 是**失败输出**的字节哈希，不因为
期望 1 就改变口径。

## 2. PRD baseline 六问码表（唯一码表：`src/codist/review_rubric.py::RULES`）

| 题面 id | 固定码 | 问什么 | 证据要求 |
|---|---|---|---|
| `prd-baseline#1` | `E_RUBRIC_PRD_ANCHOR` | 锚点是否被正确理解 | 锚点（`<project>/<doc>#NN`）或 `REQ-<n>` |
| `prd-baseline#2` | `E_RUBRIC_PRD_UNCLARIFIED` | 讨论里没澄清就被写进需求 | 锚点或 `REQ-<n>` |
| `prd-baseline#3` | `E_RUBRIC_PRD_OMITTED` | 锚点之间“理所应当”却被遗漏的需求 | 锚点或 `REQ-<n>` |
| `prd-baseline#4` | `E_RUBRIC_PRD_MERGE` | 该合并/拆分/去重的需求 | 锚点或 `REQ-<n>` |
| `prd-baseline#5` | `E_RUBRIC_PRD_CONTRADICTION` | 前后矛盾 | 锚点或 `REQ-<n>` |
| `prd-baseline#6` | `E_RUBRIC_PRD_UNVERIFIABLE` | 空泛到不可工程化/不可验证 | 锚点或 `REQ-<n>` |

结构闸门（不在六问里，但缺一即拒）：

| 码 | 触发 | 形态 |
|---|---|---|
| `E_RUBRIC_QUESTION_MISSING` | 六问少任一题面 id | 每个缺失题面一条，path=`/rubric/questions/<id>`，文案点名该题面的固定码与证据要求 |
| `E_RUBRIC_EVIDENCE_MISSING` | finding 或答案的 `evidence` 解析不到锚点/REQ（含空、对象、未知格式） | path 指到 `/findings/<i>/evidence` 或 `/rubric/questions/<id>/evidence` |
| `E_RUBRIC_ANSWER_SHAPE` | `verdict` 不是 `clear\|finding` | 判级只有这两个值 |
| `E_RUBRIC_ANSWER_UNBOUND` | 答案判 `finding` 但报告里没有同码 finding | 判级与 finding 只能有一处 |
| `E_RUBRIC_OMISSION_UNGROUNDED` | 声称遗漏但机器候选集里没有 | **降级 P2 债**（不参与 `ok`），候选集是机器下限 |
| `E_RUBRIC_SCOPE` | 题面与 type/mode 不匹配 | PRD 首版 baseline、有上一版 delta |

机器候选集（`review_checks.prd_omission_candidates`，返回 `(候选, problems)`）：读
`reqdiscuss/*/coverage.json` 的锚点判定（`verdict=prd`）与**已注册** PRD 快照的
`machine.requirements`；锚点判了 `prd` 但 PRD 里没有那条 REQ ⇒ 候选。读不到计划
pin / PRD 快照 / coverage 文件时返回 `E_RUBRIC_FACTS_UNREADABLE`（不按“没有候选”
放行）。`test_c3` 的夹具里 `#07` 判 `prd → REQ-142`（PRD 没有）⇒ 候选恰为 `REQ-142`；
`#08` 的 `REQ-140` 在 PRD 里 ⇒ 不算候选。

## 3. PRD delta：五档推导依据与出口对照

档位**不由报告声明**：`review_checks.prd_delta_level` 用 `review_model.stage(root, …)`
从账本既有事件（`arch.registered` / `milestones.confirmed` / `drawing.validated` /
`task.*` / `milestone.closed` / `drawing.closed`）算六档 stage，再由
`review_rubric.delta_level` 折成五档（`架构完成` → `仅架构完成`，`仅架构` 是 REQ-133
原文别名；`无架构` 没有可算档位 → `""`，delta 直接拒）。报告里的
`rubric.delta.level` 只是被核对的声明。

| 档位 | 账本事实（推导依据） | 必须有（floor） | 允许 |
|---|---|---|---|
| 仅架构完成 | `arch.registered` 且无 `milestones.confirmed` | 无（架构受影响时加 `arch_amend`） | `arch_amend` |
| 里程碑已确认 | 有 `milestones.confirmed`，无 `drawing.validated` | 无（受影响面驱动） | `arch_amend`、`milestone_adjust` |
| 已出图未开工 | 有 `drawing.validated`，无 `task.*`/收口 | `drawing_revise` | `arch_amend`、`milestone_adjust`、`drawing_revise` |
| 已开工 | 有归属得上的 `task.*`（或曾收口后重开） | `milestone_adjust`、`drawing_revise` | 同上 |
| 已完工 | 归属得上的 `milestone.closed` / `drawing.closed` 晚于 `drawing.reopened` | `conflict_first`（**必须排第一**）、`milestone_adjust`、`drawing_revise` | 全部四个 |

影响面（`review_checks.prd_delta_impact`）同样从注册事实算：已注册图纸快照的
`scope.req_refs`（→ `drawings` 与 `drawing_for_req`）、计划的
`requirement_milestone`（→ `milestones`）、已注册 ARCH 的 `components[].req_refs`
（→ `arch`）；`implemented_code` = 档位已完工且确有受影响图纸。`required_exits =
影响面 ∪ 档位 floor`（`conflict_first` 永远排第一）。

**最新版本以账本为准**：`_latest_drawings` 用 `drawing.validated` 的
`(drawing_id, revision)` 求每张图纸的账本最新 revision，再要求注册投影的最新
revision 与之一致；账本有而投影没有、或投影落后（如账本 rev2、投影 rev1）都返回
`E_RUBRIC_FACTS_UNREADABLE`——否则旧版会掩盖新版新增的影响面。计划缺
`prd`/`arch` pin、`milestones` 数组或 `requirement_milestone` 对象同样拒绝。

拒绝点：

| 码 | 触发 |
|---|---|
| `E_RUBRIC_DELTA_DIFF_MISSING` | `rubric.delta` 或 `rubric.delta.diff` 缺失/为空 |
| `E_RUBRIC_DELTA_DIFF_SHAPE` | diff 段/键不在闭集、`added/removed` 不是 REQ id 字符串数组、`changed` 条目缺 REQ id、**显式 null**（字段存在就必须是数组） |
| `E_RUBRIC_DELTA_LEVEL` | 声明档位 ≠ 机器档位（或没声明、或机器档位不可算） |
| `E_RUBRIC_DELTA_EXIT` | 未知出口 / 该档不允许的出口 / 缺必需出口 / 已完工时 `conflict_first` 不在首位 |
| `E_RUBRIC_DELTA_DISPOSITION` | `diff.requirements.removed` 里任一 REQ 的 `{drawing,code,arch}` 缺一条；图纸处置还必须点名真实受影响图纸 |
| `E_RUBRIC_FACTS_UNREADABLE` | 档位/影响面的事实读不到（账本、注册投影、快照、计划、ARCH）：fail-closed，并保留题面结论的 payload（`level`/`required_exits`/`impact`） |

## 4. 已知边界

- 本任务不改 `src/codist/review.py`（不在可写清单内）：题面由 `review_checks` 的
  service 入口（`prd_baseline` / `check_prd_delta`）暴露，CLI 接线归后续任务。图里
  W-20/W-21 的 CLI 负例仍只证明 `review check` 对未登记 root 走 `E_FIELD_MISSING`，
  真正的六问/delta 判定证据是 `02r4`/`03r4` 两条测试。
- delta 的 `diff` 内容由评审声明（升版前的 PRD 尚未注册）；机器核的是**形状 + 影响面
  + 出口**，字节等价性由 T09 的 `bind_inputs` 负责。形状是严格判据：不认识的段/键、
  非 REQ id、显式 null 都拒，不做“过滤后继续”。
- 候选集是**下限**：集外“遗漏”只能记 P2 债，不判红；债的 owner/到期由 `review_debt`
  消费（T12）。
- `rubric` 是 `@2` 的**可选**段（`review_schema.OPTIONAL_REPORT_FIELDS`），只做容器级
  形状；未登记字段、非对象题面段仍拒。序列化只排集合语义列表（`omissions` /
  `drawing_advice`），`delta.exits` 等有序声明原样保留（`PrdDelta.test_c5` 有往返断言）。
