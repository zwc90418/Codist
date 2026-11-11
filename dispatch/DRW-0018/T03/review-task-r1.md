# DRW-0018 / T03 自评审任务（r1）

你是只读评审者。仓库 `F:\codist`，只评审 **DRW-0018 / T03「@7 升为首次注册强制版本」**。
**不要跑测试套件**（会挂死，且评审要独立于 worker 的运行）；只读文件、看 diff 与证据。
输出 P0/P1/P2/P3 分级，每条给 `file:line` 与一句可执行修法，最后给 `可收/不可收`。

## 1 事实来源（原文）

### 图纸 T03（drawings/DRW-0018.md:523-671，rev3）

- 步骤：C-11…C-15 分别执行 `py -m unittest tests.test_m5c_rules.SchemaPromotion.test_c1` … `test_c5`，均 expect_exit 0。
- 交付物：
  - D-05 `src/codist/declarations.py`，shape `MIN_REGISTERABLE_SCHEMA=7`，REQ-126；
  - D-06 `tests/test_m5c_rules.py`，shape "SchemaPromotion 四条 case"（AC 实为五条 c1…c5），REQ-126；
  - D-07 `skills/codist-flow/SKILL.md`，shape "do/intent/expect 与 produces|infrastructure 教学"，REQ-126。
- done_when.fail：「只改常量没迁夹具」「对已注册 @6 图回溯判红」。
- must_not：「跳过夹具迁移直接翻闸」。

### PRD-0001 REQ-126（prd/PRD-0001.md:1587-1595）

> 对任一未注册的 (drawing_id, revision)，首次注册必须是 codist/drawing@7，@6 及以下一律拒；已注册的旧版本只读、可审计、可收口，不重判；已注册的 (id, revision) 不得以 @6 重新注册。配套迁移测试夹具与 skill 教学，并附 RUN6 收据。

### PRD-0001 AC-151（prd/PRD-0001.md:3684-3720）

> c1 新图 @6 首次注册被拒；c2 新图 @7 首次注册放行；c3 已注册 @6 图的 check 不因本条变红；c4 @7 图缺少 do/intent/expect 被拒；c5 已注册的 (id, revision) 以 @6 重新注册被拒。

### reqdiscuss 锚点（reqdiscuss/codist/2026-11-11-m5c-drawing-contract.md:44）

> `codist/drawing@7` 从"可注册"变成"首次注册必须"：`MIN_REGISTERABLE_SCHEMA` 升到 7，`@6` 及以下首次注册一律拒（`E_CHECK_MISSING /schema`），已注册的 `@6` 图仍可读、可审计、可收口，不回溯判红。配套：`tests/` 里 16 个文件的 27 处 `@6` 字面量迁到 `@7`；skill 明写每步 `do`/`intent`/`expect` 与交付物 `produces`|`infrastructure` 二选一；`docs/capability-baseline.json` 与 `docs/DRAWING-CODES.md` 同步。

## 2 改动清单（相对 HEAD 6c7fcad）

允许文件（任务 prompt）：`src/codist/declarations.py`、`tests/test_m5c_rules.py`、
`skills/codist-flow/SKILL.md`、`tests/` 下因 @6→@7 必须迁移的测试/夹具、`dispatch/DRW-0018/T03/`、`docs/`。

### 2.1 生产代码

- `src/codist/declarations.py`
  - `MIN_REGISTERABLE_SCHEMA = 7`（原 6），更新注释与模块 docstring 的首次注册口径。
  - `register_check` 的拒收文案改为「首次注册必须是 codist/drawing@7；@6 及以下只读兼容，不用于新注册」，码与 path 仍为 `E_CHECK_MISSING /schema`。
  - 已注册分支（`registered` 为真）不跑版本下限，仍只做 `--require-checks` 六项判定；未改。
- `src/codist/drawing_codes.py`（**越出 prompt 允许清单，见 §5 的偏差说明**）
  - 仅同步两个码的 fix 文案：`E_SCHEMA_UNSUPPORTED`、`E_CHECK_MISSING`。
  - 原因：`tests/test_drawing_codes_have_fix.py::test_document_is_a_projection_of_the_constants` 要求 docs/DRAWING-CODES.md 的 fix 列与常量逐字一致；只改 docs 会新增 2 条失败。
- `docs/DRAWING-CODES.md` §8.10 两行 fix 同步（注册下限措辞）。`docs/capability-baseline.json` 只在 `capability` 字段登记码名，不含注册下限文案，未改。

### 2.2 测试与夹具

- `tests/test_m5c_rules.py` 新增 `class SchemaPromotion`，`test_c1…test_c5` 五条逐条对应 AC-151：
  - c1 `@6`/`@5`/`@1` 首次注册 → `E_CHECK_MISSING /schema`；
  - c2 `@7` 首次注册 → 0 finding（同块换 @6 仍拒作对照）；
  - c3 已注册 @6：`register_check` 0 finding，且 `drawing.validate_machine` 不产生 `E_CHECK_MISSING /schema`；
  - c4 @7 缺 `do`/`intent`/`expect`：`check_steps(version=7)` 逐键只报对应 path；`drawing.validate_machine` 真跑到 `E_STEP_INTENT`；
  - c5 已注册 (id, rev) 以 @6 重注册（内容不同 hash）→ 拒；同块精确重放仍放行（幂等）。
- `tests/drawing_support.py` 新增 `upgrade_to_v7` 与 `next_wiring_id`：给原 @6 全注册夹具补 @7 强制件（do/intent/expect、deliverable 的 produces|infrastructure、created 覆盖、接线可达）。
- `tests/arch_support.py`：`pin()` 不再顺手把 schema 写成 @6；schema 由调用方/`upgrade_to_v7` 决定。
- `tests/change_support.py`：`base_block`/`repair_candidate`/`scope_candidate`/`two_task_rev1`/`foreign_block` 改为产出 @7 可注册块；`_add_entry` 用 `next_wiring_id` 避免与升级补边撞号；scope 缩减时撤掉 demo.late 模块；foreign 换模块时只留一条接线。
- 5 个直接用 pin() 做全注册的测试补 `upgrade_to_v7`：`test_drawing_contract.py`、`test_check_registry.py`、`test_registration_idempotent.py`、`test_milestone_frozen.py`、`test_artifact_closure.py`。
- `test_drawing_contract.py::test_first_registration_requires_latest_schema`：降到 @3 时同步移除 @7 才登记的 `do` 键。
- `test_resolution_chain.py::test_first_registration_must_be_latest`：@4/@5/@6 全拒、@7 放行（原断言 @6 放行）。
- `test_artifact_closure.py::test_exemption_is_a_warning_and_still_registers`：produces 的 error_code 换成已登记码 `E_TECH_SUBSET`（@7 起 `produces` ref 必须可解析；原 `E_UNUSED_DEMO` 不存在）。
- 静态夹具由既有生成器 `py dispatch/M3/B4/build-fixtures.py`（未改动该脚本）用同一套 change_support 重建：`tests/fixtures/{amend-cycle,scope-change,multi-drawing,skip-resume,task-freeze}` 共 137 个文件，其中 45 个图纸 .md 现在是 @7。

### 2.3 夹具迁移表（字面量层面）

直接 `@6`→`@7`（10 处，8 个文件）：

| 文件 | 处数 | 原因 |
|---|---:|---|
| tests/change_support.py | 1 | dry-run 记录里的依据版本随夹具升 @7 |
| tests/test_arch_impact_gate.py | 1 | 影响面 gate 夹具，schema 与判据无关 |
| tests/test_arch_rollback.py | 1 | pin 过期夹具，schema 与判据无关 |
| tests/test_artifact_review.py | 1 | 评审占位门夹具，schema 与判据无关 |
| tests/test_code_capability_trace.py | 1 | 能力基线门夹具，schema 与判据无关 |
| tests/test_impact_matrix.py | 3 | 影响面夹具，schema 与判据无关 |
| tests/test_prd_review_waiver.py | 1 | PRD 豁免门夹具，schema 与判据无关 |
| tests/test_review_debt.py | 1 | 评审债务枚举夹具，schema 与判据无关 |

另 `tests/arch_support.py::pin()` 删掉写 `codist/drawing@6` 的那一行（1 处），schema 改由调用方给 @7。

保留的 @6 最小样本（8 个文件，22 处，全部是 @6 语义本身或真实已注册图）：

| 文件 | 处数 | 为什么保留 |
|---|---:|---|
| tests/test_declaration_model.py | 2 | `SCHEMA_VERSIONS` 表与 `schema_version()` 映射必须含 @6（版本表事实） |
| tests/test_m5b_checks.py | 2 | `test_at6_*`：@6 下 do 字段未知、intent 不判的版本边界 |
| tests/test_m5c_rules.py | 6 | T01 的 @6 不回溯样本 + T03 c1/c2/c3/c5 的对照 |
| tests/test_drawing_arch_pin.py | 7 | @6 的 ARCH pin 门（REQ-82/AC-101）与真实 DRW-0001/2/3 的 @6 审计 |
| tests/test_arch_schema_versions.py | 1 | `as_if_version=6` 的 pin 门边界 |
| tests/test_entry_relabel.py | 1 | `test_at6_is_judged_too`：@6 也要判换属主 |
| tests/test_declaration_at2.py | 1 | 真实已注册图 DRW-0002 仍是 @6（只读/审计样本） |
| tests/test_resolution_chain.py | 2 | `audit_version(@6)==6` 与“@6 不得首次注册”的反例 |

静态夹具里另有 3 个 @6 图纸（`audit/ghost-entry` 2 个、`impact/lower-bound-bad` 1 个）：都是只读/审计夹具，未走注册，按“已注册 @6 仍可读”保留。

## 3 证据（worker 实跑，命令 + 退出码）

工作目录 `F:\codist`，前缀 `$env:PYTHONPATH='F:\codist\src'`，解释器 `py`。
完整输出见 `dispatch/DRW-0018/T03/evidence-r1.txt` 与 `full-suite3.log`。

| 命令 | 退出码 |
|---|---|
| `py -m unittest tests.test_m5c_rules.SchemaPromotion.test_c1` | 0 |
| `py -m unittest tests.test_m5c_rules.SchemaPromotion.test_c2` | 0 |
| `py -m unittest tests.test_m5c_rules.SchemaPromotion.test_c3` | 0 |
| `py -m unittest tests.test_m5c_rules.SchemaPromotion.test_c4` | 0 |
| `py -m unittest tests.test_m5c_rules.SchemaPromotion.test_c5` | 0 |
| `py -m unittest tests.test_m5c_rules` | 0（17 tests） |
| `py -m codist.drawing check drawings/DRW-0018.md --stage list` | 0（pass） |
| `py -m codist.drawing check drawings/DRW-0017.md --stage list` | 0（pass，已注册 @6 不回溯） |
| `py -m unittest discover -s tests -t .` | 1，**仅** `tests.test_review_record.ReviewRecordShapeTest.test_real_root_with_real_record_has_zero_findings`（任务注明的既有失败），2494 tests |

## 4 请评审什么

1. c1…c5 是否逐条真的证住 AC-151；c3 是否证的是“已注册 @6 不因本条变红”而不是绕过判据。
2. `register_check` 的已注册分支是否仍不回溯判红；未注册分支是否只剩 @7 口径。
3. 夹具迁移是否“迁全”：保留 @6 的 8 个文件是否都能解释成最小必要样本；有没有该迁没迁、或顺手改坏无关断言。
4. `upgrade_to_v7` 是否为了过 @7 规则而伪造了与测试语义相关的事实（尤其自动补 wiring/authority、created、infrastructure）。
5. `src/codist/drawing_codes.py` 的 2 行 fix 文案同步是否属于必要（投影测试），是否应判 P1/P2 还是可收。
6. 是否有新增失败被隐藏/跳过；docs 与 skill 是否与机器判据一致。

## 5 已知偏差

- prompt 的允许文件清单不含 `src/codist/drawing_codes.py`，但 docs 的码表是 `DRAWING_CODES` 的逐行投影：只同步 docs 而不改常量，会新增 2 条失败。worker 选择同步 2 行 fix 文案并在收据/report 里 propose(repair) 该文件，请评审判定是否可收。
- prompt 写“16 个文件约 27 处 @6 字面量迁 @7”；实际保留了 8 个文件 22 处 @6（理由见 §2.3）。其余通过 `upgrade_to_v7` 与 137 个静态夹具文件完成迁移，45 个夹具图纸已是 @7。

收据：`dispatch/DRW-0018/T03/receipt.md`（正在写）；本任务文件：`dispatch/DRW-0018/T03/review-task-r1.md`。
