# DRW-0018 / T02 自评审任务（r3）

> **只读评审**：禁止修改仓库、禁止 commit/push、**禁止运行测试套件**
> （全量约 5.5 分钟，会挂死评审通道）。允许读文件、`git diff`、只读探测。
> 按 **P0/P1/P2/P3** 分级，每条给 `file:line`，最后一行给 `结论：可收` 或
> `结论：不可收`。

## 0 r1 / r2 结论与整改（本轮复审的入口）

- r1 **不可收**：P2=`not target.is_file()` 把“已存在目录”当“尚未创建”放行；
  P3=收据缺席。整改：区分“不存在 / 存在但不是文件 / 普通文件”三段；补
  `test_existing_non_file_target_rejected`；收据已补齐。
- r2 **不可收**：P2=`Path.exists()` 对**断链符号链接/junction** 返回假，仍被当成
  “尚未创建”放行（文件级 created 覆盖 + 顺序检查均通过 → 零 finding；旧实现会拒）；
  无 P0/P1/P3。整改如下。

### 0.1 r2 P2 整改（`src/codist/drawing_checks.py:1150-1166`）

```python
                target = Path(root) / ref
                if not os.path.lexists(target):
                    # REQ-125：... 尚未创建的文件只判路径归属与创建顺序 ...
                    # 用 lexists 而不是 exists：断链符号链接/junction 自身存在，
                    # 按“已存在但不是文件”拒，不能当成尚未创建（r2 评审 P2）。
                    continue
                if not target.is_file():
                    # 路径存在但不是普通文件（目录、断链符号链接/junction 等）：
                    # 不是“尚未创建”，保留方法级拒绝，避免既有非文件吞掉方法引用。
                    add(findings, "E_CREATED_COVERAGE", field_path,
                        f"被引用的测试方法 {method} 无法证明：{ref} 存在但不是文件")
                    continue
                if not _ast_has_method(target, class_name, method):
                    add(... "文件存在不能代替方法存在" ...)
```

判定口径：`os.path.lexists` 判“路径自身是否存在”（不跟随链接）；为真但
`is_file()` 为假 → 拒；为假（真正不存在，含父目录不存在）→ 按 REQ-125 豁免；
是普通文件 → 仍按 AST 判方法。

### 0.2 断链回归（`tests/test_m5c_rules.py:476-510`）

`CreatedCoverage.test_broken_link_target_rejected`：临时 root 下建真实目录
`tests/`，把 `tests/test_future.py` 做成一个**目标不存在的目录 junction**
（POSIX 用 `symlink_to(..., target_is_directory=True)` 的悬空链接；Windows 用
`cmd /c mklink /J`，与仓库既有链接测试同法），先断言
`link.exists() is False` 且 `os.path.lexists(link) is True`；T01 `created` 覆盖该
路径、T02 引用 `tests.test_future.FutureCase.test_new` → 断言恰好 1 条
`E_CREATED_COVERAGE`、路径 `/tasks/0/steps/0/run/cmd`、消息含“不是文件”。

## 1 权威判据（原文，未变）

### 1.1 REQ-125（`prd/PRD-0001.md:1576-1584`，唯一权威；明确修正 REQ-120）

> 本条修正 REQ-120 的方法级判据，冲突时以本条为准：方法级 AST 只对已存在的测试文件生效；由本图 created 覆盖、尚未创建的文件只判路径归属与创建者不晚于引用者，方法级证据留给实现阶段。

REQ-120（`prd/PRD-0001.md:1520-1530`）仍保留：`authority_of` 只是行为归属、不算创建；
“引用测试方法时该方法必须在被引用文件里按 AST 真实存在，文件存在不能代替方法存在”；
同一任务内的步骤先后不判。

### 1.2 AC-150（`prd/PRD-0001.md:3654-3682`）

> 本图创建的测试文件免方法级 AST：c1 已存在文件里的方法存在时放行；c2 文件由本图 created 覆盖但未创建时放行；c3 文件既不存在也无 created 覆盖时被拒；c4 由更晚任务创建时被拒。

verify cases：`py -m unittest tests.test_m5c_rules.CreatedCoverage.test_c1` … `test_c4`，
`expect_exit 0`。

### 1.3 讨论记录（`reqdiscuss/codist/2026-11-11-m5c-drawing-contract.md:31-42`）

> 方法级判据只对**已存在的测试文件**生效。对由本图 `declarations.created` 覆盖、
> 尚未创建的测试文件，只能判路径归属与创建者不晚于引用者；方法级证据留给实现阶段。
> **文件级判据保持现状（两向都查）。**

### 1.4 图纸 T02 段（`drawings/DRW-0018.md:383-521`，rev3）

- 步骤 C-06…C-09 = 四条 unittest case，`expect_exit: 0`；`done_when.evidence` 同。
- `done_when.fail`：**对未创建文件仍要求 AST**、**放行没有 created 覆盖的引用**。
- 交付物：D-03 `check_created_coverage` 对 created 覆盖的未创建文件只判路径与顺序；
  D-04 `tests/test_m5c_rules.py` 的 `CreatedCoverage` 四条 case；
  D-10 `tests/test_m5b_checks.py` 的 `CreatedCoverage` 类迁到新口径。
- `must_not`：**把 created 覆盖当成方法存在证明**。

## 2 改动清单（相对 HEAD `0dc54ca`）

`git diff --numstat`（不含 `AGENTS.md` 与 untracked `scripts/`，二者非本轮）：

```text
16  4   src/codist/drawing_checks.py
25  0   tests/test_m5b_checks.py
228 9   tests/test_m5c_rules.py
```

### 2.1 `src/codist/drawing_checks.py`（`check_created_coverage`，1106-1176）

- docstring：`REQ-120 / REQ-125`；文件级两向都查；方法级只对已存在文件生效。
- 方法级三段分支（见 §0.1）。
- 文件级判据（`hits`、更晚任务、`_existing_declared`）、`_created_paths`、
  `authority_of` 不参与创建、同任务 `>` 比较均未改。

### 2.2 `tests/test_m5c_rules.py`（+228/−9）

- 新增 `class CreatedCoverage`（406-570）：
  - `test_c1`（418）：已有 `tests/test_demo.py` + `DemoCase.test_present`、`created`
    覆盖 → 0 finding；反面引用 `test_missing` → 仍拒（删掉 AST 会红）。
  - `test_c2`（512）：T01 created 覆盖 `tests/test_future.py`、T02 引用
    `tests.test_future.FutureCase.test_new`；先断言文件不存在 → 0 finding。
  - `test_c3`（531）：文件不存在、无 created → 恰好 1 条，路径锁定，消息含
    `tests/test_none.py`。
  - `test_c4`（549）：T01 引用、T02 created → 恰好 1 条，消息含“更晚”。
  - `test_existing_non_file_target_rejected`（453）：r1 P2 回归（普通目录）。
  - `test_broken_link_target_rejected`（476）：r2 P2 回归（断链 junction / 悬空 symlink）。
- 顺带清 T01 遗留 P3：`TechSubset.test_c3` 四名字改为逐项 `subTest` 断言
  `argparse`/`json`/`pathlib`/`unittest` 各 0 finding。

### 2.3 `tests/test_m5b_checks.py`（+25）

- 只动 `CreatedCoverage` 类（1037）：类 docstring + 新增
  `test_created_future_test_method_accepted`（1104）。
- AC-145 七个方法名与语义不动；其余类未动（`git diff` 只有这两处）。

## 3 本轮实跑证据（命令 + 退出码）

解释器 `py`，`$env:PYTHONPATH='F:\codist\src'`。原始输出：
`dispatch/DRW-0018/T02/evidence-r3.txt`、`full-suite3.log`。

| # | 命令 | 退出码 | 关键输出 |
|---|---|---|---|
| C-06 | `py -m unittest tests.test_m5c_rules.CreatedCoverage.test_c1` | **0** | `Ran 1 test ... OK` |
| C-07 | `py -m unittest tests.test_m5c_rules.CreatedCoverage.test_c2` | **0** | `Ran 1 test ... OK` |
| C-08 | `py -m unittest tests.test_m5c_rules.CreatedCoverage.test_c3` | **0** | `Ran 1 test ... OK` |
| C-09 | `py -m unittest tests.test_m5c_rules.CreatedCoverage.test_c4` | **0** | `Ran 1 test ... OK` |
| — | `py -m codist.drawing check drawings/DRW-0018.md --stage list` | **0** | `pass` |
| — | `py -m unittest tests.test_m5b_checks` | **0** | `Ran 53 tests ... OK` |
| — | `py -m unittest tests.test_m5c_rules` | **0** | `Ran 11 tests ... OK` |
| 回归 | `py -m unittest tests.test_m5c_rules.CreatedCoverage.test_existing_non_file_target_rejected` | **0** | `Ran 1 test ... OK` |
| 回归 | `py -m unittest tests.test_m5c_rules.CreatedCoverage.test_broken_link_target_rejected` | **0** | `Ran 1 test ... OK` |
| 全量 | `py -m unittest discover -s tests -t .` | **1** | `Ran 2488 tests in 331.731s` / `FAILED (failures=1)` |

全量唯一失败仍是**已知既有失败**：

```text
FAIL: tests.test_review_record.ReviewRecordShapeTest.test_real_root_with_real_record_has_zero_findings
AssertionError: 1 != 0
```

归因（与 T01 收据一致）：`DRW-0018.scope.req_refs` 在测试钉住的 PRD rev17 里不存在；
T01 已在 HEAD `4e467b5` 的干净 worktree 单跑复现；本轮未改 `drawings/`、`prd/`、
`tests/test_review_record.py`。测试数 2481 → 2486（r1）→ 2487（目录回归）→
2488（断链回归），失败集合不变。

收据路径：`dispatch/DRW-0018/T02/receipt.md`。

## 4 请重点复审

1. **r2 P2 是否真正闭合**：`os.path.lexists` 是否覆盖断链 symlink 与 Windows
   junction（本机 `lexists=True`、`exists=False`、`is_file=False`）？断链回归是否
   真能捕获“用 exists 代替 lexists”的退回？还有没有其他“路径自身存在但不是普通
   文件”的形态（FIFO、symlink loop、无权限路径）会被误放行？
2. **不能反向过头**：真正不存在（含父目录不存在）是否仍按 REQ-125 豁免？
   c2 是否仍 0 finding？有没有把“不存在”误判成“存在但不是文件”？
3. **REQ-125 主语义**：c2 是否只依赖文件级判据？有没有把 created 当方法存在证明？
   有没有放行“文件不存在且无 created”的引用？
4. **文件级保留项**：两向都查、`authority_of` 不算创建、同任务不判步骤先后是否仍成立？
5. **AC-150 四条 case 的反向能力**：删掉 AST 整段 / 更晚任务分支 / 无 created 分支，
   分别哪条测试会红？
6. **迁移边界**：m5b 是否只迁 `CreatedCoverage` 类？AC-145 七个方法名/语义是否不动？
7. **测试质量**：断言是否过弱？有无空断言、`skipTest`、`try/except` 吞失败？
8. **越权**：除三个允许文件与 `dispatch/DRW-0018/T02/` 外有无改动？`AGENTS.md` /
   `scripts/` 是否已按 §0 排除？
9. **P0/P1 级遗漏**：误报/漏报、静默吞错、门禁绕过。

最后一行写 `结论：可收` 或 `结论：不可收`。
