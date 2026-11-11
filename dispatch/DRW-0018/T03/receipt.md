# DRW-0018 / T03 收据：@7 升为首次注册强制版本

## 结论（先行）

- `MIN_REGISTERABLE_SCHEMA = 7`：未注册的 `(drawing_id, revision)` 用 `@6` 及以下首次注册一律拒（`E_CHECK_MISSING /schema`）；已注册分支不回溯，`@6` 旧图仍可读、可审计、可收口。
- AC-151 五条 case（`SchemaPromotion.test_c1…test_c5`）逐条实跑 exit 0；`tests.test_m5c_rules` 17 tests 全绿。
- 全量 `py -m unittest discover -s tests -t .`：2494 tests，仅剩任务注明的既有失败 `tests.test_review_record.ReviewRecordShapeTest.test_real_root_with_real_record_has_zero_findings`。
- 已注册 `@6` 真实图不回扫：`py -m codist.drawing check drawings/DRW-0017.md --stage list` exit 0。
- 自评审已跑 3 轮（r1/r2/r3，codex read-only），结论见 §4；r3 判定 c3 已闭环，余两项 P2 为派工/授权阻塞（RUN6 另派、`drawing_codes.py` 追认），不是实现缺陷。

## 1 逐条证据（命令 + 退出码 + 摘要）

工作目录 `F:\codist`；每条命令前 `$env:PYTHONPATH='F:\codist\src'`；解释器 `py`。
原始输出：`dispatch/DRW-0018/T03/evidence-r3.txt`、`full-suite5.log`。

| # | 命令 | 退出码 | 摘要 |
|---|---|---|---|
| C-11 | `py -m unittest tests.test_m5c_rules.SchemaPromotion.test_c1` | 0 | 1 test OK：新图 @6/@5/@1 首次注册均拒，`E_CHECK_MISSING /schema` |
| C-12 | `py -m unittest tests.test_m5c_rules.SchemaPromotion.test_c2` | 0 | 1 test OK：@7 首次注册 0 finding；同块换 @6 仍拒 |
| C-13 | `py -m unittest tests.test_m5c_rules.SchemaPromotion.test_c3` | 0 | 1 test OK：已注册 @6 的 `register_check` 0 finding；`drawing.check_file` 走**未替换的六项真实检查器**全链 0 finding，重放不追加注册事件 |
| C-14 | `py -m unittest tests.test_m5c_rules.SchemaPromotion.test_c4` | 0 | 1 test OK：@7 缺 do/intent/expect 各报对应 `E_STEP_INTENT` path，`validate_machine` 真跑到 |
| C-15 | `py -m unittest tests.test_m5c_rules.SchemaPromotion.test_c5` | 0 | 1 test OK：已注册 (id,rev) 以 @6 重注册拒；精确重放仍幂等放行 |
| — | `py -m unittest tests.test_m5c_rules` | 0 | 17 tests OK（T01/T02/T03 全部） |
| — | `py -m codist.drawing check drawings/DRW-0018.md --stage list` | 0 | `pass` |
| — | `py -m codist.drawing check drawings/DRW-0017.md --stage list` | 0 | `pass`（已注册 @6 图不回溯判红） |
| 全量 | `py -m unittest discover -s tests -t .` | 1 | 2494 tests；仅既有失败 1 条（见下），无新增失败 |
| RUN6（规则侧） | `py -m codist.drawing check E:\codist_run5\drawings\DRW-0001.md --stage list --root E:\codist_run5` | 0 | 同一份 RUN5 输出图（@7，8 任务/89 步）+ 新规则：0 条 `E_*`，仅 14 条 `W_ORDER_DECLARED_ONLY` 警告；RUN5 的 79 条 `E_CREATED_COVERAGE` 与 143 条 `E_TECH_SUBSET` 已消失。输出见 `run6-check.log` |

全量唯一失败（任务书已注明，非本轮引入）：

```
FAIL: test_real_root_with_real_record_has_zero_findings
(tests.test_review_record.ReviewRecordShapeTest)
AssertionError: 1 != 0  (report["machine"]["failed"])
```

补充验证（同轮，均 exit 0）：`tests.test_drawing_codes_have_fix` 12 tests（docs 码表投影）；受影响模块子集 228 tests（drawing_contract / check_registry / registration_idempotent / milestone_frozen / artifact_closure / change_dependency_e2e / drawing_amend / multi_drawing / resolution_chain / task_freeze / scope_change_log / skip_resume）；迁移字面量的 15 个模块 275 tests。

### RUN6 规则侧收据（REQ-126「附 RUN6 收据」）

- 方法沿用 RUN5 的冻结沙箱 `E:\codist_run5`（run4 seq1–4 前缀，工具/输入冻结）与 RUN5 的
  agent 输出图 `drawings/DRW-0001.md`（@7，8 任务 / 89 步 / 43 交付物）；**只换规则与工具**，
  输入图一字未改，`--stage list` 只读、不写沙箱。
- 结果：`exit 0`，0 条 `E_*`，14 条 `W_ORDER_DECLARED_ONLY`。这 14 条逐条对应 T02–T06 的具体
  `depends_on` 边：这些边缺少与之匹配的 `consumes` 消费关系（图中入口与 T08 交付物确有
  `consumes`，不是“全图都没写”）；按规则是声明证据不足，不能自动推出执行顺序错误。
- 对照 RUN5：当时阻塞的 `E_CREATED_COVERAGE 79` + `E_TECH_SUBSET 143` 已由 T01/T02 判据修正
  与 T03 下限共同消掉；没有新的 block finding。
- 边界：本收据是**规则侧** RUN6（同一输出图复验），没有再派 agent 用新 skill 重新生成一张图；
  重新生成需要新沙箱与新派工（会写 `E:\` 与 `dispatch/RUN6`，越出 T03 允许路径），列为本轮
  需督导裁决的续作。

## 2 改动清单

### 2.1 生产代码

| 文件 | 改动 |
|---|---|
| `src/codist/declarations.py` | `MIN_REGISTERABLE_SCHEMA=7`；注释与模块 docstring 改为“@7 是首次注册唯一版本，@6 及以下只读兼容”；`register_check` 拒收文案改为“首次注册必须是 codist/drawing@7；@6 及以下只读兼容，不用于新注册”（码/path 不变：`E_CHECK_MISSING /schema`）；已注册分支逻辑未动 |
| `src/codist/drawing_codes.py` | **偏差**：仅同步 `E_SCHEMA_UNSUPPORTED` / `E_CHECK_MISSING` 两行 fix 文案，使 `docs/DRAWING-CODES.md` 的码表投影测试继续成立（见 §5） |
| `docs/DRAWING-CODES.md` | §8.10 两行 fix 同步注册下限（`@1–@6` 只读、新图必须 @7）；`docs/capability-baseline.json` 只登记码名、无注册下限文案，未改 |

### 2.2 教学

`skills/codist-flow/SKILL.md`：

- 阶段 4 产出 schema 改 `codist/drawing@7`，并加一段：新图用 @6 及以下首次注册被 `E_CHECK_MISSING /schema` 拒；已注册旧图只读/可审计/可收口；同一 `(id, rev)` 不得以 @6 重注册。
- 必写字段：交付物 `produces` 与 `infrastructure{owner,reason}` **二选一**；每步写 `do` + `intent(red|green)` + `expect` + `run`，先红（非 0）后绿（0）。
- 「图纸声明要说真话」补一条同样口径。

### 2.3 测试与夹具

新增 `tests/test_m5c_rules.py::SchemaPromotion`（`test_c1…test_c5`），只断言码/路径/关键语义，不断言整句文案。

共享夹具迁移（让原 @6 全注册夹具在 @7 下仍是合法图）：

| 文件 | 改动 |
|---|---|
| `tests/drawing_support.py` | 新增 `upgrade_to_v7`：补 do/intent/expect、deliverable 的 produces\|infrastructure、首个任务 `created` 覆盖、@7 接线可达（声明模块必须被入口走到）；新增 `next_wiring_id` |
| `tests/arch_support.py` | `pin()` 不再把 schema 写成 @6；schema 由调用方/`upgrade_to_v7` 决定 |
| `tests/change_support.py` | `base_block` / `repair_candidate` / `scope_candidate` / `two_task_rev1` / `foreign_block` 产出 @7 块；`_add_entry` 用 next_wiring_id；scope 缩减撤掉 demo.late 模块；foreign 换模块只留一条接线 |
| `tests/test_drawing_contract.py` | `at3_signed` 升 @7；降到 @3 的“必须最新 schema”用例同步移除 @7 的 `do` 键 |
| `tests/test_check_registry.py` | `registered_block` 升 @7（缺项门用例语义不变） |
| `tests/test_registration_idempotent.py` | `fresh_block` 升 @7 |
| `tests/test_milestone_frozen.py` | `signed` 升 @7 |
| `tests/test_artifact_closure.py` | 全阶段豁免用例升 @7；produces 的 error_code 改为已登记码 `E_TECH_SUBSET`（原 `E_UNUSED_DEMO` 不是真码，@7 起 ref 必须可解析） |
| `tests/test_resolution_chain.py` | 首次注册下限用例改为 @4/@5/@6 拒、@7 放行 |

#### 夹具迁移表（字面量 @6→@7，共 10 处 / 8 个文件）

| 文件 | 处数 | 原因 |
|---|---:|---|
| tests/change_support.py | 1 | dry-run 依据版本随夹具升 @7 |
| tests/test_arch_impact_gate.py | 1 | 影响面 gate 夹具，schema 与判据无关 |
| tests/test_arch_rollback.py | 1 | pin 过期夹具，schema 与判据无关 |
| tests/test_artifact_review.py | 1 | 评审占位门夹具，schema 与判据无关 |
| tests/test_code_capability_trace.py | 1 | 能力基线门夹具，schema 与判据无关 |
| tests/test_impact_matrix.py | 3 | 影响面夹具，schema 与判据无关 |
| tests/test_prd_review_waiver.py | 1 | PRD 豁免门夹具，schema 与判据无关 |
| tests/test_review_debt.py | 1 | 评审债务枚举夹具，schema 与判据无关 |

另 `tests/arch_support.py::pin()` 删掉 1 处 `codist/drawing@6` 赋值。
静态夹具用既有生成器 `py dispatch/M3/B4/build-fixtures.py`（脚本未改，exit 0）重建：
`tests/fixtures/{amend-cycle,scope-change,multi-drawing,skip-resume,task-freeze}` 共 137 个文件变化，
其中 45 个 `.md` 现为 `@7`（25 个图纸/候选稿 + 20 个 `dry-run.md`）；未顺手改无关断言。

#### 保留的 @6 最小必要样本（8 个 py 文件 / 23 处 + 3 个静态夹具图纸）

| 文件 | 处数 | 为什么保留 |
|---|---:|---|
| tests/test_declaration_model.py | 2 | `SCHEMA_VERSIONS` 表与 `schema_version()` 必须含 @6（版本表事实） |
| tests/test_m5b_checks.py | 2 | `test_at6_*`：@6 下 do 未知、intent 不判的版本边界 |
| tests/test_m5c_rules.py | 7 | T01 的 @6 不回溯样本 + T03 的 c1/c2/c3/c5 对照 |
| tests/test_drawing_arch_pin.py | 7 | @6 的 ARCH pin 门（REQ-82/AC-101）+ 真实 DRW-0001/2/3 的 @6 审计 |
| tests/test_arch_schema_versions.py | 1 | `as_if_version=6` 的 pin 门边界 |
| tests/test_entry_relabel.py | 1 | `test_at6_is_judged_too`：@6 也要判换属主 |
| tests/test_declaration_at2.py | 1 | 真实已注册图 DRW-0002 仍是 @6（只读/审计样本） |
| tests/test_resolution_chain.py | 2 | `audit_version(@6)==6` 与“@6 不得首次注册”反例 |

静态夹具 3 个：`tests/fixtures/audit/ghost-entry/{DRW-0001,DRW-0002}.md`、`tests/fixtures/impact/lower-bound-bad/drawings/DRW-0001.md`——只读/审计夹具，不走注册，按“已注册 @6 仍可读”保留。

## 3 全量与迁移核对

- 全量 2494 tests，1 条既有失败（§1）。
- 起始 74 条失败（翻闸后未迁夹具）已全部消化；处理路径只有两种：把新图夹具升 @7（共享 upgrader + 静态夹具同源重建），或保留 @6 作为版本边界/已注册样本；未放宽任何判据。
- `tests/` 中 `codist/drawing@6` 字面量从 29 处降到 23 处，保留项见 §2.3 表。

## 4 自评审轮次

| 轮次 | 任务文件 | 结论 | P0 | P1 | P2 | P3 | 处置 |
|---|---|---|---|---:|---:|---:|---|
| r1 | `review-task-r1.md` → `codex-r1.md` | 不可收（无 P0/P1） | 0 | 0 | 3 | 1 | P2-1 c3 假阳性：改走 `drawing.check_file` 真全链（含 register_check + 幂等重放不追加事件），`tests/test_m5c_rules.py::SchemaPromotion.test_c3`；P2-2 RUN6：补规则侧收据（§1）；P2-3 `drawing_codes.py`：保留并请督导裁决（§5）；P3 计数：改「25 图纸/候选 + 20 dry-run」 |
| r2 | `review-task-r2.md` → `codex-r2.md` | 不可收（无 P0/P1） | 0 | 0 | 3 | 2 | P2-1 c3 仍替换五项检查器：改为 `_clean_at7_root` + 真实六项全链（不替换任何模块），`check_file == []` 且事件数不变；P2-2 RUN6：边界维持并升级为督导派工项（§5/§6）；P2-3 `drawing_codes.py`：维持追认请求；P3 计数/日志：更新为 23 处、r2 日志与 `check_file` 口径；P3 warning：限定为 T02–T06 的 14 条边 |
| r3 | `review-task-r3.md` → `codex-r3.md` | 不可收（无 P0/P1；余两项为派工/授权阻塞） | 0 | 0 | 2（非实现缺陷） | 2（已修） | P2-1 c3 已闭环（真实六项、无替换、过 `register_check`、幂等）；P2-2 RUN6 转督导另派会话（worker 无法在 T03 允许路径内闭环）；P2-3 `drawing_codes.py` 转督导 repair 裁决；P3-1 证据引用改 `evidence-r3.txt`/`full-suite5.log`；P3-report 已补 `report.md` |

## 5 偏差 / propose(repair)

1. **越出允许文件清单 1 个：`src/codist/drawing_codes.py`**（2 行 fix 文案）。
   - 理由：`docs/DRAWING-CODES.md` 是 `DRAWING_CODES` 的逐行投影（`tests/test_drawing_codes_have_fix.py`），只改 docs 会新增 2 条失败，违反“除既有失败外不许新增失败”。
   - 影响面：仅展示文案，无判据/常量语义变化。
   - 请督导裁决：追认这 2 行同步，或要求撤回 docs 同步并接受 docs 与实现不一致（worker 倾向追认）。
2. prompt 的“16 个文件约 27 处 @6 迁 @7”与实际有差：保留 8 个 py 文件 23 处 @6（理由见 §2.3），其余靠共享 upgrader 与 137 个静态夹具文件完成迁移（45 个 `.md` 为 @7，其中图纸/候选 25 个）。未把“版本边界/已注册旧图”的 @6 样本硬迁成 @7。
3. `tests/artifact_closure` 的全阶段豁免夹具把 `produces` 的 error_code 从 `E_UNUSED_DEMO` 换成 `E_TECH_SUBSET`：@7 起 `produces.ref` 必须可解析，假码会先被 `E_DELIVERABLE_INDEX` 拒；测试目的（无人消费的豁免 warning）不变。
4. RUN6 只交了规则侧收据（同一 RUN5 输出图 + 新工具，`--stage list` exit 0、0 条 block）。用新 skill 重新派 agent 生成一张图属于新一轮实验，需要新沙箱（`E:\`）与 `dispatch/RUN6` 写入，越出 T03 允许路径；若督导要求“同提示词从头重跑”，请另派工。

## 6 需要督导裁决的点

- 偏差 1 是否追认（`src/codist/drawing_codes.py` 两行文案）。
- 保留 @6 样本的口径是否按 §2.3 接受（尤其 `test_drawing_arch_pin.py` 的 7 处）。
- RUN6：r2/r3 评审判定“同一 RUN5 输出图的规则侧复验不能验证新 skill 的生成过程、`--stage list` 也不过首次注册门”，因此 **不放行 REQ-126 的完整验收**；请督导另派独立会话完成 RUN6（新沙箱 + `dispatch/RUN6` + agent 生成），或明确登记承接任务。worker 无法在 T03 允许路径内自行闭环。
