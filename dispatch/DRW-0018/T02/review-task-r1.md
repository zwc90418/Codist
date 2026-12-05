# DRW-0018 / T02 自评审任务（r1）

> **只读评审**：禁止修改仓库、禁止 commit/push、**禁止运行测试套件**
> （`py -m unittest ...` 全量约 6 分钟，会挂死评审通道）。允许读文件、`git diff`、
> 只读的 `py -c` 探测。评审结论只写成文字，不写回仓库。
> 评审者按 **P0/P1/P2/P3** 分级，每条给 `file:line`，最后一行给 `结论：可收` 或
> `结论：不可收`。

## 0 背景与边界

施工任务是 **DRW-0018 / T02「本图创建的测试文件免方法级 AST」**。T01 已由上一轮
worker 完成并提交（`src/codist/drawing_checks.py` 的 REQ-124 部分），本轮只做 T02。

本轮允许改的文件（实际也只改了这些）：

- `src/codist/drawing_checks.py`
- `tests/test_m5c_rules.py`
- `tests/test_m5b_checks.py`（只迁 `CreatedCoverage` 类）
- `dispatch/DRW-0018/T02/` 下的收据与评审记录

未改 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`reqdiscuss/`；
未 commit、未 push。

**工作区状态说明（请勿把这两项算成本轮改动）**：`git status` 里还有

- `M AGENTS.md`：会话期间由外部（督导侧 DSH 派工段）写入，本 worker 未触碰；
- `?? scripts/`：本轮开始前就存在的 untracked 派工脚本，本 worker 未触碰。

## 1 权威判据（原文）

### 1.1 REQ-125（`prd/PRD-0001.md:1576-1584`，唯一权威；明确修正 REQ-120）

> 本条修正 REQ-120 的方法级判据，冲突时以本条为准：方法级 AST 只对已存在的测试文件生效；由本图 created 覆盖、尚未创建的文件只判路径归属与创建者不晚于引用者，方法级证据留给实现阶段。

REQ-120（`prd/PRD-0001.md:1520-1530`，被修正；其中仍保留的要点）：

> 图纸任一步骤引用的 `src/`、`tests/` 路径必须由不晚于该任务的 `created` 覆盖，或属于本图声明且工作树里已存在的既有文件；`authority_of` 只是行为归属，不算创建。引用测试方法时该方法必须在被引用文件里按 AST 真实存在，文件存在不能代替方法存在。……同一任务内的步骤先后不判。

### 1.2 AC-150（`prd/PRD-0001.md:3654-3682`）

> 本图创建的测试文件免方法级 AST：c1 已存在文件里的方法存在时放行；c2 文件由本图 created 覆盖但未创建时放行；c3 文件既不存在也无 created 覆盖时被拒；c4 由更晚任务创建时被拒。

verify cases（expect_exit 0）：

- `py -m unittest tests.test_m5c_rules.CreatedCoverage.test_c1`
- `py -m unittest tests.test_m5c_rules.CreatedCoverage.test_c2`
- `py -m unittest tests.test_m5c_rules.CreatedCoverage.test_c3`
- `py -m unittest tests.test_m5c_rules.CreatedCoverage.test_c4`

### 1.3 讨论记录（`reqdiscuss/codist/2026-11-11-m5c-drawing-contract.md:31-42`）

> `E_CREATED_COVERAGE` 的方法级判据（按 AST 证明测试方法存在）只对**已存在的测试文件**生效。
> 对由本图 `declarations.created` 覆盖、尚未创建的测试文件，只能判路径归属与创建者不晚于引用者；
> 方法级证据留给实现阶段的门（执行时自然证明）。**文件级判据保持现状（两向都查）。**
>
> 判据草稿：c1 引用的测试方法在其文件已存在且方法真实存在 → 放行；c2 引用方法、文件由本图
> `created` 覆盖但尚未创建 → 放行（只判路径与创建顺序）；c3 引用方法、文件既不存在也无
> `created` 覆盖 → 拒；c4 引用方法、由更晚的任务创建 → 拒。

### 1.4 图纸 T02 段（`drawings/DRW-0018.md:383-521`，rev3）

- 任务：`T02` / `title: 本图创建的测试文件免方法级 AST` / `kind: build` / `depends_on: [T01]`。
- 步骤 C-06…C-09：分别执行 `tests.test_m5c_rules.CreatedCoverage.test_c1`…`test_c4`，
  `expect_exit: 0`。
- `done_when.evidence`: C-06…C-09。
- `done_when.fail`: **对未创建文件仍要求 AST**、**放行没有 created 覆盖的引用**。
- 交付物：
  - D-03 `src/codist/drawing_checks.py`：`check_created_coverage` 对 created 覆盖的未创建文件只判路径与顺序（REQ-125）。
  - D-04 `tests/test_m5c_rules.py`：`CreatedCoverage` 四条 case（REQ-125）。
  - D-10 `tests/test_m5b_checks.py`：`CreatedCoverage` 类迁到显式声明口径（REQ-124/125 取代文本抽取与文件级 AST）。
- `must_not`: **把 created 覆盖当成方法存在证明**。

## 2 改动清单与 diff 摘要

### 2.1 `src/codist/drawing_checks.py`（+9/−9；`check_created_coverage` 在 1106-1163）

```diff
-    """REQ-120：步骤引用的 ``src/`` / ``tests/`` 路径必须有生产者。
+    """REQ-120 / REQ-125：步骤引用的 ``src/`` / ``tests/`` 路径必须有生产者。
 
     - 只认 ``declarations.created``（``authority_of`` 只是行为归属，不算创建）；
     - 创建者任务不得晚于引用任务（同一任务内不判步骤先后）；
     - 没有 created 时，只有“本图声明且工作树已存在”的既有文件才免创建；
-    - 引用测试方法时按 AST 判它在被引用文件里真实存在，文件存在不能代替方法。
+    - 文件级判据两向都查：无 created 且不存在 → 拒；由更晚任务创建 → 拒；
+    - 引用测试方法时按 AST 判它在被引用文件里真实存在，但**只对已存在的文件生效**：
+      本图 ``created`` 覆盖、尚未创建的文件只判路径归属与创建顺序，方法级证据留给
+      实现阶段（REQ-125 修正 REQ-120；与 ``_test_target_ok`` 的交付物口径一致）。
     只在 ``codist/drawing@7`` 生效。
     """
@@ 1146,13 +1149,10 @@
                 target = Path(root) / ref
                 if not target.is_file():
-                    add(
-                        findings,
-                        "E_CREATED_COVERAGE",
-                        field_path,
-                        f"被引用的测试方法 {method} 无法证明：{ref} 不存在",
-                    )
-                elif not _ast_has_method(target, class_name, method):
+                    # REQ-125：本图 created 覆盖、尚未创建的文件只判路径归属与创建
+                    # 顺序（上面两条文件级判据已两向判过），不在这里补方法级拒绝。
+                    continue
+                if not _ast_has_method(target, class_name, method):
                     add(
```

口径：文件级判据原样不动（`hits` / 更晚任务 / 无 created 且不存在）；方法级只把
`not target.is_file()` 从“报无法证明”改成 `continue`，**已存在的文件仍走
`_ast_has_method`**。同一文件里 `_test_target_ok`（741-822）对 REQ-119 交付物已经是
“存在才判 AST、未创建但 created 覆盖则放行”的口径，本改动与其一致。

### 2.2 `tests/test_m5c_rules.py`（+167/−9）

- 模块 docstring 增 T02 说明；import 增 `check_created_coverage`。
- 新增 helper `_created` / `_coverage_task` / `_coverage_block`（365-401）。
- 新增 `class CreatedCoverage`（404-511）：
  - `test_c1`（416）：临时 root 里 `tests/test_demo.py` 有 `DemoCase.test_present`，
    `created` 覆盖该文件，引用方法 → 期望 0 finding；**反面**：同文件引用
    `DemoCase.test_missing` → 仍报 `E_CREATED_COVERAGE`，锁“文件存在不能代替方法存在”。
  - `test_c2`（451）：T01 `created` 覆盖 `tests/test_future.py`、T02 引用
    `tests.test_future.FutureCase.test_new`；先断言文件确实不存在 → 期望 0 finding。
  - `test_c3`（470）：引用 `tests.test_none.NoneCase.test_x`，文件不存在、无 created →
    期望恰好 1 条 `E_CREATED_COVERAGE`，路径锁 `/tasks/0/steps/0/run/cmd`，消息含
    `tests/test_none.py`。
  - `test_c4`（488）：T01 引用、T02 `created` 覆盖 → 恰好 1 条，
    消息含“更晚”。
- 顺带清 T01 遗留 P3：`TechSubset.test_c3` 的
  `decision="argparse + json + pathlib + unittest（全部标准库）"` 改为 `for name in
  ("argparse", "json", "pathlib", "unittest")` 逐项 `subTest` 断言 0 finding
  （只动测试，不动判据）。

### 2.3 `tests/test_m5b_checks.py`（+25）

- `CreatedCoverage`（1037）加类 docstring；新增
  `test_created_future_test_method_accepted`（1104）：T01 created 覆盖
  `tests/test_future.py`、T02 引用 `tests.test_future.FutureCase.test_new`，文件不存在
  → 0 finding。
- AC-145 的七个方法名与语义不动：`test_later_created_rejected`（1048）、
  `test_no_creator_rejected`（1065）、`test_earlier_created_accepted`（1077）、
  `test_same_task_created_accepted`（1091）、`test_authority_only_rejected`（1122）、
  `test_missing_test_method_rejected`（1140）、`test_existing_declared_file_accepted`（1188）。
- **其余类未动**（`git diff` 里只有上述两处）。

## 3 本轮实跑证据（命令 + 退出码）

解释器 `py`，`$env:PYTHONPATH='F:\codist\src'`。原始输出：
`dispatch/DRW-0018/T02/evidence-r1.txt`、`full-suite1.log`。

| # | 命令 | 退出码 | 关键输出 |
|---|---|---|---|
| C-06 | `py -m unittest tests.test_m5c_rules.CreatedCoverage.test_c1` | **0** | `Ran 1 test ... OK` |
| C-07 | `py -m unittest tests.test_m5c_rules.CreatedCoverage.test_c2` | **0** | `Ran 1 test ... OK` |
| C-08 | `py -m unittest tests.test_m5c_rules.CreatedCoverage.test_c3` | **0** | `Ran 1 test ... OK` |
| C-09 | `py -m unittest tests.test_m5c_rules.CreatedCoverage.test_c4` | **0** | `Ran 1 test ... OK` |
| — | `py -m codist.drawing check drawings/DRW-0018.md --stage list` | **0** | `pass` |
| — | `py -m unittest tests.test_m5b_checks` | **0** | `Ran 53 tests ... OK` |
| — | `py -m unittest tests.test_m5c_rules` | **0** | `Ran 9 tests ... OK` |
| 全量 | `py -m unittest discover -s tests -t .` | **1** | `Ran 2486 tests in 351.506s` / `FAILED (failures=1)` |

全量唯一失败为**已知既有失败**（与 T01/T02 无关，上一轮收据已归因）：

```text
FAIL: tests.test_review_record.ReviewRecordShapeTest.test_real_root_with_real_record_has_zero_findings
AssertionError: 1 != 0
```

归因：`DRW-0018` 的 `scope.req_refs`（REQ-124/125/126）在测试钉住的 PRD rev17 里不存在；
T01 已在 HEAD `4e467b5` 的干净 worktree 单跑复现同一失败。本轮测试数 2481 → 2486
（m5c +4、m5b +1），除该既有失败外无新增失败。

`DRW-0018` 自身是 `@6`，而两条规则都只在 `@7` 生效，所以 C-05/drawing check 只证明入口
不因改动变红；判据执行证据是 `tests/test_m5c_rules.py` 里的 case 与
`TechSubset.test_entry_wiring`。

收据路径：`dispatch/DRW-0018/T02/receipt.md`。

## 4 请逐条评审（每条给 `file:line`，按 P0/P1/P2/P3 分级）

1. **语义边界**：REQ-125 的两个分支是否精确落地？特别是
   （a）文件存在但 `created` 由更晚任务声明（文件级已拒，是否还应/不应再补 AST 拒绝）；
   （b）文件不存在、无 created、但属于本图 module `path_prefix` 覆盖的既有声明路径；
   （c）同一任务内 created + 引用（不判步骤先后）。有没有漏判或误判？
2. **AC-150 四条 case 的真实性**：每条是否确实会让实现失败？特别地，**如果把方法级
   AST 整段删掉，现有哪条测试会红？**（应能指向 m5c `test_c1` 的反面断言，或 m5b
   `test_missing_test_method_rejected` / AC-145 c6。）这决定了“免 AST”不会退化成
   “不再判 AST”。
3. **保留项**：文件级判据两向是否仍都查？`authority_of` 是否仍不算创建？同任务不判
   步骤先后是否仍成立？
4. **测试迁移边界**：`tests/test_m5b_checks.py` 是否只迁了 `CreatedCoverage` 类，
   其余类未动？AC-145 的七个 case 方法名/语义是否保持？
5. **测试质量**：是否真的调用 `check_created_coverage`？断言是否过弱（只断言“有
   finding”、没锁路径/条数/关键语义词）？有无空断言、`skipTest`、`try/except` 吞失败？
6. **越权**：有没有改到 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、
   `reqdiscuss/`？`AGENTS.md` 与 `scripts/` 的两处工作区改动是否已按 §0 说明排除？
7. **P0/P1 级遗漏**：语义错、误报/漏报、把 created 覆盖当成方法存在证明、静默吞错、
   门禁被绕过。

最后一行写 `结论：可收` 或 `结论：不可收`。
