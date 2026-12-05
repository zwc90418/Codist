# DRW-0018 / T02 自评审任务（r4）

> **只读评审**：禁止修改仓库、禁止 commit/push、**禁止运行测试套件**
> （全量约 5.5 分钟，会挂死评审通道）。允许读文件、`git diff`、只读探测。
> 按 **P0/P1/P2/P3** 分级，每条给 `file:line`，最后一行给 `结论：可收` 或
> `结论：不可收`。

## 0 r1 / r2 / r3 结论与整改（本轮复审的入口）

- r1 **不可收**：P2=`not target.is_file()` 把“已存在目录”当“尚未创建”放行；
  P3=收据缺席。整改：区分“不存在 / 存在但不是文件 / 普通文件”；补目录回归；
  收据补齐。
- r2 **不可收**：P2=`Path.exists()` 对断链符号链接/junction 返回假，被当“尚未创建”
  放行（created 覆盖 + 顺序检查通过 → 零 finding；旧实现会拒）。整改：改用
  `os.path.lexists()`；补断链回归（Windows junction / POSIX 悬空 symlink）。
- r3 **不可收**：P2=`lexists()` 吞掉 `lstat()` 的 `OSError`（`PermissionError`、
  `ELOOP`），把“存在性无法确认”当“尚未创建”豁免 → created 覆盖下零 finding；
  P3=收据仍写 `exists()` 口径、把 `evidence-r2.txt` 标为最终。整改如下。

### 0.1 r3 P2 整改（`src/codist/drawing_checks.py:1150-1188`）

```python
                target = Path(root) / ref
                try:
                    os.lstat(target)
                except (FileNotFoundError, NotADirectoryError):
                    # REQ-125：... 尚未创建的文件只判路径归属与创建顺序 ...
                    # 只对“明确不存在”（含父路径不是目录）豁免；断链链接用 lstat
                    # 仍能看见，不会被当成未创建（r2 评审 P2）。
                    continue
                except OSError:
                    # 存在性无法确认（权限、链接循环等）：不豁免，结构化拒绝，
                    # 不能把“探测失败”当成“尚未创建”（r3 评审 P2）。
                    add(findings, "E_CREATED_COVERAGE", field_path,
                        f"被引用的测试方法 {method} 无法证明：{ref} 的存在性无法确认")
                    continue
                if not target.is_file():
                    # 路径存在但不是普通文件（目录、断链链接等）→ 拒
                    ...
                    continue
                if not _ast_has_method(target, class_name, method):
                    add(... "文件存在不能代替方法存在" ...)
```

判定口径：`os.lstat` 成功 = 路径自身存在（不跟随末段链接）；`FileNotFoundError` /
`NotADirectoryError` = 明确不存在 → 按 REQ-125 豁免；其它 `OSError` = 无法确认 →
拒；存在但 `is_file()` 为假 → 拒；普通文件 → AST。

### 0.2 r3 P2 回归（`tests/test_m5c_rules.py:514-540`）

`CreatedCoverage.test_unconfirmed_existence_rejected`：用
`mock.patch("codist.drawing_checks.os.lstat", side_effect=...)` 分别注入
`PermissionError(EACCES)` 与 `OSError(ELOOP)`；T01 `created` 覆盖
`tests/test_future.py`、T02 引用其方法 → 断言恰好 1 条 `E_CREATED_COVERAGE`、
路径 `/tasks/0/steps/0/run/cmd`、消息含“存在性无法确认”。

### 0.3 r3 P3 整改

`dispatch/DRW-0018/T02/receipt.md` 已按 r4 实现与 `evidence-r4.txt` 同步：
§1 结论、§2 证据表、§3 口径、§4 轮次表、§6 P3 均不再出现“`exists()` 为最终口径”。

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
- 交付物：D-03 `check_created_coverage`；D-04 `tests/test_m5c_rules.py` 的
  `CreatedCoverage` 四条 case；D-10 `tests/test_m5b_checks.py` 的 `CreatedCoverage`
  类迁到新口径。
- `must_not`：**把 created 覆盖当成方法存在证明**。

## 2 改动清单（相对 HEAD `0dc54ca`）

`git diff --numstat`（不含 `AGENTS.md` 与 untracked `scripts/`，二者非本轮）：

```text
29  4   src/codist/drawing_checks.py
25  0   tests/test_m5b_checks.py
257 9   tests/test_m5c_rules.py
```

### 2.1 `src/codist/drawing_checks.py`（`check_created_coverage`，1106-1188）

- docstring：`REQ-120 / REQ-125`；文件级两向都查；方法级只对已存在文件生效；
  豁免只认“明确不存在”。
- 方法级分支（见 §0.1）。
- 文件级判据（`hits`、更晚任务、`_existing_declared`）、`_created_paths`、
  `authority_of` 不参与创建、同任务 `>` 比较均未改。

### 2.2 `tests/test_m5c_rules.py`（+257/−9）

- 新增 `class CreatedCoverage`（408-601）：
  - `test_c1`（420）：已有 `tests/test_demo.py` + `DemoCase.test_present`、`created`
    覆盖 → 0 finding；反面引用 `test_missing` → 仍拒（删掉 AST 会红）。
  - `test_c2`（543）：T01 created 覆盖 `tests/test_future.py`、T02 引用
    `tests.test_future.FutureCase.test_new`；先断言文件不存在 → 0 finding。
  - `test_c3`（562）：文件不存在、无 created → 恰好 1 条，路径锁定，消息含
    `tests/test_none.py`。
  - `test_c4`（580）：T01 引用、T02 created → 恰好 1 条，消息含“更晚”。
  - `test_existing_non_file_target_rejected`（455）：r1 P2 回归（普通目录）。
  - `test_broken_link_target_rejected`（478）：r2 P2 回归（断链 junction / 悬空 symlink）。
  - `test_unconfirmed_existence_rejected`（514）：r3 P2 回归（lstat 权限/ELOOP 注入）。
- 顺带清 T01 遗留 P3：`TechSubset.test_c3` 四名字改为逐项 `subTest` 断言
  `argparse`/`json`/`pathlib`/`unittest` 各 0 finding。

### 2.3 `tests/test_m5b_checks.py`（+25）

- 只动 `CreatedCoverage` 类（1037）：类 docstring + 新增
  `test_created_future_test_method_accepted`（1104）。
- AC-145 七个方法名与语义不动；其余类未动（`git diff` 只有这两处）。

## 3 本轮实跑证据（命令 + 退出码）

解释器 `py`，`$env:PYTHONPATH='F:\codist\src'`。原始输出：
`dispatch/DRW-0018/T02/evidence-r4.txt`、`full-suite4.log`。

| # | 命令 | 退出码 | 关键输出 |
|---|---|---|---|
| C-06 | `py -m unittest tests.test_m5c_rules.CreatedCoverage.test_c1` | **0** | `Ran 1 test ... OK` |
| C-07 | `py -m unittest tests.test_m5c_rules.CreatedCoverage.test_c2` | **0** | `Ran 1 test ... OK` |
| C-08 | `py -m unittest tests.test_m5c_rules.CreatedCoverage.test_c3` | **0** | `Ran 1 test ... OK` |
| C-09 | `py -m unittest tests.test_m5c_rules.CreatedCoverage.test_c4` | **0** | `Ran 1 test ... OK` |
| — | `py -m codist.drawing check drawings/DRW-0018.md --stage list` | **0** | `pass` |
| — | `py -m unittest tests.test_m5b_checks` | **0** | `Ran 53 tests ... OK` |
| — | `py -m unittest tests.test_m5c_rules` | **0** | `Ran 12 tests ... OK` |
| 回归 | `py -m unittest tests.test_m5c_rules.CreatedCoverage.test_existing_non_file_target_rejected` | **0** | `Ran 1 test ... OK` |
| 回归 | `py -m unittest tests.test_m5c_rules.CreatedCoverage.test_broken_link_target_rejected` | **0** | `Ran 1 test ... OK` |
| 回归 | `py -m unittest tests.test_m5c_rules.CreatedCoverage.test_unconfirmed_existence_rejected` | **0** | `Ran 1 test ... OK` |
| 全量 | `py -m unittest discover -s tests -t .` | **1** | `Ran 2489 tests in 334.997s` / `FAILED (failures=1)` |

全量唯一失败仍是**已知既有失败**：

```text
FAIL: tests.test_review_record.ReviewRecordShapeTest.test_real_root_with_real_record_has_zero_findings
AssertionError: 1 != 0
```

归因（与 T01 收据一致）：`DRW-0018.scope.req_refs` 在测试钉住的 PRD rev17 里不存在；
T01 已在 HEAD `4e467b5` 的干净 worktree 单跑复现；本轮未改 `drawings/`、`prd/`、
`tests/test_review_record.py`。测试数 2481 → 2486 → 2487 → 2488 → 2489，
失败集合不变。

收据路径：`dispatch/DRW-0018/T02/receipt.md`。

## 4 请重点复审

1. **r3 P2 是否真正闭合**：`os.lstat` 成功/`FileNotFoundError`/`NotADirectoryError`/
   其它 `OSError` 四态是否覆盖完整？是否存在应豁免却被归到 `OSError` 的常见情形
   （如 Windows 路径长度、保留名）导致误报？反过来，是否存在“探测失败”仍被豁免的
   退路？
2. **不能反向过头**：真正不存在（含父目录不存在、父路径是文件）是否仍按 REQ-125
   豁免？c2 是否仍 0 finding？断链链接是否仍被 lstat 看见？
3. **REQ-125 主语义**：c2 是否只依赖文件级判据？有没有把 created 当方法存在证明？
   有没有放行“文件不存在且无 created”的引用？
4. **文件级保留项**：两向都查、`authority_of` 不算创建、同任务不判步骤先后是否仍成立？
5. **AC-150 四条 case 的反向能力**：删掉 AST 整段 / 更晚任务分支 / 无 created 分支，
   分别哪条测试会红？三条边界回归是否分别捕获目录、断链、探测失败？
6. **迁移边界**：m5b 是否只迁 `CreatedCoverage` 类？AC-145 七个方法名/语义是否不动？
7. **测试质量**：断言是否过弱？`mock.patch` 的回归是否只测实现细节而没有行为断言？
   有无空断言、`skipTest`、`try/except` 吞失败？
8. **越权**：除三个允许文件与 `dispatch/DRW-0018/T02/` 外有无改动？
9. **P0/P1 级遗漏**：误报/漏报、静默吞错、门禁绕过。

最后一行写 `结论：可收` 或 `结论：不可收`。
