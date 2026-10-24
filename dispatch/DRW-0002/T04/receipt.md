# T04 施工收据：字段认领与注册前八问

| 项 | 值 |
|---|---|
| 图纸 | `drawings/DRW-0002.md` **rev14**（`953991a6…`，账本 seq 60） |
| 任务 | **T04**（D-01…D-04；C-01…C-05） |
| 开工 HEAD | `3642f68`（19:10 自记）；督导的派工提交 `3fbc183` 在 19:12 落到同一分支 |
| 自审基线 | **`3fbc183`**（T04 改动前的最后一个提交；见 §6 的说明） |
| 实现提交 | `1a414ea`（checklist.py + manual.jsonl + 两份夹具）、`d9d5570`（31 条收据）、`d735f32`/`b97726a`/`15d9673`（收据与 proposal）、C-05 提交（T02 的派生式断言） |
| 环境 | `E:\python\python.exe` 3.12.9；`PYTHONPATH=F:\codist\src`；`PYTHONIOENCODING=utf-8` |
| 结论 | **C-01…C-05 全 0**；终局 discover **591 条 / 0 failures / 0 skip**（C-05 按督导裁决 B 修掉 T02 的陈旧断言） |

## 1. 步骤收据

| C | 命令 | 退出码 | 输出摘要 |
|---|---|---|---|
| C-01 | `{python} -m unittest tests.test_contract_checklist` | **0** | `Ran 31 tests` / `OK` |
| C-02 | `{python} -m codist.drawing check drawings/DRW-0002.md` | **0** | `pass` |
| C-03 | `{python} -m unittest tests.test_drawing_contract` | **0** | `Ran 38 tests` / `OK` |
| C-04 | `{python} -m unittest tests.test_contract_checklist tests.test_drawing_contract` | **0** | `Ran 69 tests` / `OK` |
| C-05 | `{python} -m unittest discover -s tests -t .` | **0** | `Ran 591 tests` / `OK`（0 failures / 0 skip） |

C-05 的附带复跑（督导裁决 B 的授权改动后）：

| 命令 | 退出码 | 输出摘要 |
|---|---|---|
| `{python} -m unittest tests.test_ownership` | 0 | `Ran 30 tests` / `OK` |
| `{python} -m codist.drawing check drawings/DRW-0002.md` | 0 | `pass` |
| `{python} -m codist.drawing check drawings/DRW-0001.md` | 0 | `pass` |
| `{python} -m codist.plan --check` | 0 | `docs\PROGRESS.md 与派生结果一致` |

附加复跑（硬约束 3、W-04/W-13 的反向证据）：

| 命令 | 退出码 | 首行 |
|---|---|---|
| `{python} -m codist.drawing check drawings/DRW-0001.md` | 0 | `pass`（`@1`、整图无 checklist，不套新语义） |
| `{python} -m codist.drawing check tests/fixtures/declarations/missing-question.md` | 2 | `E_CHECKLIST_MISSING …缺第 8 问「证据」…` |
| `{python} -m codist.drawing check tests/fixtures/declarations/dangling-decision.md` | 2 | `E_CHECKLIST_DANGLING … DEC-99 …` |

两条负例的全量 findings **各只有一条**，首行即对应码（W-04 / W-13 的 `negative_case`）。

## 2. 交付物

| D | 落点 | 要点 |
|---|---|---|
| D-01 | `src/codist/checklist.py`（398 行） | 八问按**固定位置**判（顺序即位置）；缺项/空答案 → `E_CHECKLIST_MISSING`；REQ/AC 不在本图 `scope`、`DEC-nn` 不在本图 `declarations.decisions` → `E_CHECKLIST_DANGLING`；只有任务声明了 `declarations.checklist` 才判 |
| D-02 | 同上 | `FIELD_REQUIREMENTS` 表（15 个必填字段 → REQ-21/22/23/42/49/61）；`intent` 闭集 `red/green`；`prerequisite` 四谓词闭集 + 参数按对象 id 校验；`package_installed` 用 `find_spec` 判真/假 |
| D-03 | `dispatch/M1/manual.jsonl` | **12 条**、`status=open`、`by/at/evidence` 空串；字段 `ac_id/owner/due/by/at/evidence/status`；`due=2026-11-06`、`owner=supervisor` |
| D-04 | `tests/test_contract_checklist.py`（31 条）+ `missing-question.md`、`dangling-decision.md` | 八问缺项/指不到/换位/第九问/空答案；字段无认领；`intent=yellow`；`task_blocked`；`package_installed` 两态；manual 缺文件/缺字段/过期/重复/verified 三件套 |

`checklist.py` 的 `check(block, findings, root=".")` 与 `drawing.py` 的三参调用一致（F6）。

## 3. 字段认领与门闸（需要评审看的一点）

`FIELD_REQUIREMENTS` 把 PRD rev11 里**确实定义了语义**的字段映射到认领 REQ：

```
tasks/depends_on/steps/traces → REQ-21      architecture/confirmation/scope/milestone → REQ-22
deliverables/expected/must_not/done_when → REQ-23      prerequisite → REQ-42/49
intent → REQ-42                              declarations → REQ-61
```

字段出现、而上述 REQ/AC 都不在图 `scope` 里 → `E_FIELD_NO_REQUIREMENT`。

门闸是「图里有任务声明 `contracts` 含 `codist/checklist`」。理由：`@1` 旧图（DRW-0001）
与三份 `@2` 声明夹具的 scope 只有 REQ-01/AC-01，直接套新语义会立刻判红，违反硬约束 3；
本图 T04 的 `declarations.contracts` 正是 `codist/checklist` v1，所以 C-02 真的走了这条判定
（单元收据 `test_field_without_requirement_is_rejected` 从 scope 删掉 REQ-23 → 4 条 finding）。

**合同观察（留给 rev15）**：`forbidden` 与 `touches` 是 `TOP_REQUIRED`/`TASK_REQUIRED`，
但 PRD rev11 里没有 REQ 定义它们（`DRAWING-EXPERIMENT.md` P4 的原始缺口）。把它们放进
`FIELD_REQUIREMENTS` 会让本图与旧图都无解，所以本实现不收它们；rev15 要么补 REQ，要么删字段。

## 4. manual.jsonl

12 行，按 `ac_id` 排序：`AC-02/05/07/33/34/37/54/57/58/59/60/61`。样例：

```json
{"ac_id": "AC-02", "owner": "supervisor", "due": "2026-11-06", "by": "", "at": "", "evidence": "", "status": "open"}
```

校验器：`check_manual(root, today=…)` 判形状/过期/重复；`manual_status(root, ac_id, today=…)`
返回 `verified` / `unverified`；`pending_manual` 给未判定清单。缺文件 → 全部 `unverified`
（不是默认通过）。`today` 可注入，判定不读墙鐘；测试固定 `2026-10-24`，不依赖运行日。
`by/at/evidence` 一个都没填（DEC-16：收口轮由督导填）。

## 5. 变更文件

| 文件 | 变更 |
|---|---|
| `src/codist/checklist.py` | 新增（398 行） |
| `dispatch/M1/manual.jsonl` | 新增（12 行） |
| `tests/fixtures/declarations/missing-question.md` | 新增（`@2` 最小图，八问少一项） |
| `tests/fixtures/declarations/dangling-decision.md` | 新增（`@2` 最小图，答案指 `DEC-99`） |
| `tests/test_contract_checklist.py` | 新增（31 条） |
| `tests/test_ownership.py` | **C-05 跨任务授权改动**（督导 2026-10-24 裁决 B）：`test_registration_reports_missing_ownership_as_present` 的缺项断言改成按 `CHECK_MODULES` + `load_checker` 现场派生，保留 `assertNotIn("ownership", …)`，不写死任何模块名 |

没有改：`drawing.py`、`declarations.py`、`ownership.py`、`decision.py`、`drawing_checks.py`、
共享夹具、`prd/**`、`reqdiscuss/**`、`drawings/**`、`ledger/**`。唯一跨任务写是
`tests/test_ownership.py`，只改上面这一条用例，且已在 `proposal-1.md` 记录裁决。

## 6. scope_drift 自审

```powershell
$base = 3fbc1832b43f568d6c70261833209b6f89dbc4aa   # T04 改动前的 HEAD
git worktree add F:\codist-t04-base $base
git diff $base HEAD > F:\codist-t04-base\t04.diff
cd F:\codist-t04-base
{python} -m codist.scope_drift check --diff t04.diff --drawing drawings/DRW-0002.md --task T04 --root .
```

**C-01…C-04 的结果：0 条 finding，退出 0**。实现 diff 恰好 5 个文件（上表），`manual.jsonl`、
两份夹具与 `test_contract_checklist.py` 都在 T04 的 `created` 里，`checklist.py` 由
`checklist#check` 与模块 `path_prefix` 派生。收据与 proposal 提交后**用最终全 diff（7 个
文件，含本文件与 `proposal-1.md`）重跑了同一命令，仍是 0 条、退出 0**。

**C-05 之后重跑（同一基线、工作树 diff 8 个文件）：1 条，且只有这一条**：

```
E_SCOPE_DRIFT tests/test_ownership.py:357 该路径的全局属主是 DRW-0002/T02，不是本任务
```

它是督导 2026-10-24 明确授权的跨任务改动（选项 B，只改 `test_registration_reports_missing_
ownership_as_present` 的缺项断言）；路径属主仍是 T02，所以 `scope_drift` 如实报出，不视为
越界。`src/**`、别的测试、`drawings/**` 的 diff 为 0。

基线说明：开工瞬间（19:10）`git rev-parse HEAD` 是 `3642f68`；19:12 督导把派工文件提交成
`3fbc183`，我的第一笔改动在它之后。若拿 `3642f68` 做 diff，多出来的只有督导自己的
`dispatch/DRW-0002/T04/{dispatch.md,prompt.md}`（非 worker 改动）。按 T02 复核 §4.2 的教训
（基线要写「派工时 HEAD」），这里用 `3fbc183` 并把它写清楚。

## 7. 终局 discover

| 命令 | 结果 |
|---|---|
| `{python} -m unittest discover -s tests -t .` | **591 tests，0 failures，0 skipped**（基线 560 + 本任务 31） |

原先 1 红是 `tests/test_ownership.py::test_registration_reports_missing_ownership_as_present`
的 `assertIn("checklist", missing)  # T04 尚未交付`。proposal-1 投给督导会话后，督导裁决
**B（派生式）**：该用例改成断言 `set(missing)` 等于「`CHECK_MODULES` 里
`load_checker(spec) is None` 的模块集合」，保留 `assertNotIn("ownership", …)`，不写死
`checklist`/`drawing_relations`/`prd_revision` 任一模块名。C-05 复跑 591/0/0。裁决记录见
`proposal-1.md` 末节。

提案的投递通道：`codist.dsh_bridge.send_prompt`（外部桥，不是 codist 的 CLI 入口；密钥只在
内存）→ 督导会话 `session-46dd84e5-0ab0-4ae9-b082-7117df0d38f7`；裁决在下一轮返回。

## 8. 未决与风险

| # | 事项 | 处置 |
|---|---|---|
| 1 | T02 的 `test_ownership.py` 写死「checklist 未交付」→ 终局 1 红 | **已关**：督导裁决 B，C-05 改成派生式，591/0/0；`scope_drift` 如实点名这一条授权改动 |
| 2 | `forbidden`/`touches` 在 PRD rev11 没有认领 REQ | 本实现不收；rev15 补 REQ 或删字段 |
| 3 | 字段认领以「`contracts: codist/checklist`」为门闸，且 REQ/AC 按本图 `scope` 解析 | 与 `@1` 只读兼容一致；`scope` 本身由 `E_TRACE_OUT_OF_SCOPE` 对 PRD 判 |
| 4 | `package_installed(false)` 不让注册失败（只影响开工） | REQ-49 的达标由 T10 的干净环境收据证明；`prerequisite_holds` 暴露真/假 |
| 5 | `checklist.py` 398 行（< 400，> 360 软水位） | 未越 `ceilings.file_lines`；若 rev15 还要加规则，先拆 |
| 6 | 八问的“第九问”（AC-79 裁决记录兜底） | 按派工要求未加；本实现显式拒绝第九项（`E_FIELD_OUT_OF_RANGE`），留给 rev15 |
