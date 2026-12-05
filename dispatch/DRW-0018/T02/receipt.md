# DRW-0018 / T02 收据（REQ-125 / AC-150）

> 结论先行：**T02 可收**（r4 评审，P0/P1/P2/P3=0）。四轮自评审：r1/r2/r3 各 1 条 P2
> （另有 2 条 P3），全部修复并复审；r4 结论“可收”。本收据只记录可复跑的事实：
> 命令、退出码、改动与评审轮次。原始输出：`evidence-r1.txt`…`evidence-r4.txt`
> （每条命令）、`full-suite1.log`…`full-suite4.log`（全量）。
>
> 本轮只写 `src/codist/drawing_checks.py`、`tests/test_m5c_rules.py`、
> `tests/test_m5b_checks.py` 与 `dispatch/DRW-0018/T02/`；未改 `prd/`、`arch/`、
> `drawings/`、`ledger/`、`reviews/`、`reqdiscuss/`；未 commit、未 push。
> 工作区另有两处**非本轮**改动：`M AGENTS.md`（会话期间外部写入的 DSH 派工段）、
> `?? scripts/`（本轮开始前就存在的 untracked 派工脚本），本 worker 未触碰。

## 1 结论

- **T02 可收**。合同四条 case（C-06…C-09）与三个交付物（D-03/D-04/D-10）已落地；
  最终证据 r4 的 10 条命令全部退 0（含 4 条 AC-150 case、drawing check、m5b 53 条、
  m5c 12 条，及三条边界回归）。
- 三轮 P2 全部修复：r1“已存在目录被当未创建” → r2“断链链接被 `exists()` 当未创建”
  → r3“`lexists()` 吞掉权限/链接循环错误，把‘无法确认’当未创建”。最终实现直接
  `os.lstat()`：仅 `FileNotFoundError` / `NotADirectoryError` 豁免；其它 `OSError`
  结构化拒绝；存在但非文件拒绝；普通文件仍按 AST 判方法。
- 全量：`Ran 2489 tests`（r4），唯一失败是**已知既有失败**
  `tests.test_review_record.ReviewRecordShapeTest.test_real_root_with_real_record_has_zero_findings`，
  与 T02 无关（归因见 §2.4）；除它之外无新增失败。
- 自评审：r1/r2/r3 不可收（各 1 条 P2 + 共 2 条 P3，全部修完），**r4 可收，
  P0/P1/P2/P3=0**。

## 2 证据（逐条命令 + 退出码 + 关键输出）

解释器 `py`，`$env:PYTHONPATH='F:\codist\src'`。各轮原始输出见 `evidence-r1.txt`…
`evidence-r4.txt`；最终证据是 `evidence-r4.txt`。

### 2.1 AC-150 四条 case（C-06…C-09）

| # | 命令 | 退出码 | 关键输出 |
|---|---|---|---|
| C-06 | `py -m unittest tests.test_m5c_rules.CreatedCoverage.test_c1` | **0** | `Ran 1 test ... OK` |
| C-07 | `py -m unittest tests.test_m5c_rules.CreatedCoverage.test_c2` | **0** | `Ran 1 test ... OK` |
| C-08 | `py -m unittest tests.test_m5c_rules.CreatedCoverage.test_c3` | **0** | `Ran 1 test ... OK` |
| C-09 | `py -m unittest tests.test_m5c_rules.CreatedCoverage.test_c4` | **0** | `Ran 1 test ... OK` |

### 2.2 入口与两套测试

| # | 命令 | 退出码 | 关键输出 |
|---|---|---|---|
| — | `py -m codist.drawing check drawings/DRW-0018.md --stage list` | **0** | `pass` |
| — | `py -m unittest tests.test_m5b_checks` | **0** | `Ran 53 tests ... OK` |
| — | `py -m unittest tests.test_m5c_rules` | **0** | `Ran 12 tests ... OK` |
| 回归 | `py -m unittest tests.test_m5c_rules.CreatedCoverage.test_existing_non_file_target_rejected` | **0** | `Ran 1 test ... OK` |
| 回归 | `py -m unittest tests.test_m5c_rules.CreatedCoverage.test_broken_link_target_rejected` | **0** | `Ran 1 test ... OK` |
| 回归 | `py -m unittest tests.test_m5c_rules.CreatedCoverage.test_unconfirmed_existence_rejected` | **0** | `Ran 1 test ... OK` |

### 2.3 全量（后台跑，不在 codex 通道）

修复前 r1（`full-suite1.log`）：

```text
Ran 2486 tests in 351.506s
FAILED (failures=1)
```

r1 P2 修复后 r2（`full-suite2.log`）：

```text
Ran 2487 tests in 348.195s
FAILED (failures=1)
```

r2 P2（断链）修复后 r3（`full-suite3.log`）：

```text
Ran 2488 tests in 331.731s
FAILED (failures=1)
FAIL: tests.test_review_record.ReviewRecordShapeTest.test_real_root_with_real_record_has_zero_findings
AssertionError: 1 != 0
```

r3 P2（存在性探测）修复后 r4（`full-suite4.log`）：

```text
Ran 2489 tests in 334.997s
FAILED (failures=1)
FAIL: tests.test_review_record.ReviewRecordShapeTest.test_real_root_with_real_record_has_zero_findings
AssertionError: 1 != 0
```

### 2.4 唯一失败的归因（既有失败，不是 T02 引入）

失败点是 `evaluate.run_chain` 的 `drawing.scope_refs` 机器检查：真实
`DRW-0018` 的 `scope.req_refs`（REQ-124/125/126）在测试钉住的 PRD rev17 里不存在。
T01 收据已在 HEAD `4e467b5` 的干净 worktree 单跑同一条测试复现同一失败；本轮未改
`drawings/`、`prd/`、`tests/test_review_record.py`，测试数 2481 → 2486 → 2487 →
2488 → 2489（T02 新增 5 条 + 3 条边界回归），失败集合不变。

## 3 改动文件与理由

| 文件 | 改动 | 为什么 |
|---|---|---|
| `src/codist/drawing_checks.py`（`check_created_coverage`，1106-1188） | 方法级 AST 分支改为：`os.lstat` 抛 `FileNotFoundError`/`NotADirectoryError`（**明确不存在**）→ 按 REQ-125 免方法级；其它 `OSError`（权限、链接循环等“存在性无法确认”）→ 拒绝；路径存在但不是普通文件（目录、断链链接）→ 拒绝；路径是普通文件 → 仍按 AST 判方法存在。docstring 补 REQ-125 与保留项 | D-03：created 覆盖的未创建文件只判路径与创建顺序；文件级判据两向保持；r1/r2/r3 P2 修复 |
| `tests/test_m5c_rules.py`（+259/−9） | 新增 `CreatedCoverage`（`test_c1`…`test_c4` 对应 AC-150）+ 三条边界回归 `test_existing_non_file_target_rejected`（普通目录）、`test_broken_link_target_rejected`（断链 junction/悬空 symlink）、`test_unconfirmed_existence_rejected`（lstat 权限/ELOOP 注入）；helper `_created`/`_coverage_task`/`_coverage_block`；`TechSubset.test_c3` 改为逐项断言 `argparse`/`json`/`pathlib`/`unittest` 四个名字（清 T01 P3） | D-04；AC-150 的 verify.cases 指向四个方法；T01 P3 只动测试不动判据 |
| `tests/test_m5b_checks.py`（+25） | 只迁 `CreatedCoverage` 类：加类 docstring + 新增 `test_created_future_test_method_accepted`；AC-145 七个方法名/语义不动；其余类未动 | D-10：旧口径迁到 REQ-125 |

关键判定口径：

- **文件级两向都查**（未改）：`created` 覆盖但创建者晚于引用者 → 拒；无 `created`
  且工作树不存在 → 拒（若本图 `module.path_prefix`/交付物名字覆盖且文件真实存在 → 放行）。
- **`authority_of` 不算创建**（未改）：只收集 `declarations.created`。
- **同任务不判步骤先后**（未改）：比较 `min(hits) > position`。
- **方法级 AST 只对已存在文件生效**：只有 `os.lstat` 报“明确不存在”
  （`FileNotFoundError` / `NotADirectoryError`）才豁免；豁免只去掉方法级拒绝，
  文件级判据仍照跑，所以“放行没有 created 覆盖的引用”不会发生。
- **边界**（三轮 P2 收敛）：路径存在但不是普通文件（目录、断链链接）→ 拒；
  存在性无法确认（权限、链接循环等 `OSError`）→ 拒，不按“未创建”豁免。

## 4 评审轮次

| 轮次 | 评审文件 | 结论 | P0/P1/P2/P3 | 处置 |
|---|---|---|---|---|
| r1 | `review-task-r1.md` → `codex-r1.md` | **不可收** | P0=0、P1=0、P2=1、P3=1 | P2：`not target.is_file()` 把既有目录当未创建放行 → 改为 `exists()`/`is_file()` 两段并补目录回归；P3：`receipt.md` 当时不存在 → 本文件补齐；提交 r2 |
| r2 | `review-task-r2.md` → `codex-r2.md` | **不可收** | P0=0、P1=0、P2=1、P3=0 | P2：`Path.exists()` 把断链符号链接/junction 当“不存在”放行 → 改用 `os.path.lexists()`，补断链回归（Windows junction / POSIX 悬空 symlink）；提交 r3 |
| r3 | `review-task-r3.md` → `codex-r3.md` | **不可收** | P0=0、P1=0、P2=1、P3=1 | P2：`lexists()` 吞掉 `lstat` 的权限/ELOOP 错误，把“无法确认”当未创建 → 改为直接 `os.lstat`，仅明确不存在错误豁免，补 `test_unconfirmed_existence_rejected`；P3：收据仍写 `exists()` 口径 → 已同步为 r4 实现与证据；提交 r4 |
| r4 | `review-task-r4.md` → `codex-r4.md` | **可收** | P0=0、P1=0、P2=0、P3=0 | 无整改；r4 确认：`lstat` 四态、文件级两向、同任务/authority 口径、m5b 迁移边界、收据口径均闭合 |

## 5 与图纸的偏差 / `propose`

- 无偏离交付物清单的改动；未改图纸、PRD、ARCH、账本、评审记录。
- 未 commit / 未 push。
- 需要督导知悉的两点：
  1. **C-05/`drawing check` 的证据强度**：`DRW-0018` 自身是 `@6`，而 REQ-125 只在
     `@7` 生效，故 `drawing check` 只证明入口不因改动变红；判据执行证据是 m5c 的
     `CreatedCoverage` case 与 `TechSubset.test_entry_wiring`。
  2. **工作区非本轮改动**：`AGENTS.md` 的 DSH 派工段由外部在会话期间写入、`scripts/`
     是既有 untracked 派工脚本；本 worker 未触碰，也未纳入本收据结论。

## 6 遗留 P3

- r1 的 P3（收据缺席）已由本文件消除。
- r3 的 P3（收据口径停留在 `exists()`、把 `evidence-r2.txt` 标为最终）已按 r4 实现
  与 `evidence-r4.txt` 同步。
- 无新增 P3。
