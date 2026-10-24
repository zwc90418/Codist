# DRW-0002 / T02 收据：属主派生与仓库级 OWNERS

合同：`drawings/DRW-0002.md` rev14（`drawing_hash 953991a6…`，账本 seq 60）。
基线：`a6b5615`（实际施工起点 `1a93ac3` 之后；见 §5 自审说明）。
环境：`{python}` = `E:\python\python.exe`；`PYTHONPATH=src`；`PYTHONIOENCODING=utf-8`。

| C | 命令 | 退出码 | 输出摘要 |
|---|---|---|---|
| C-01 | `{python} -m unittest tests.test_ownership` | 0 | `Ran 30 tests in 0.020s` / `OK` |
| C-02 | `{python} -m unittest tests.test_scope_drift_owners` | 0 | `Ran 14 tests in 0.131s` / `OK` |
| C-03 | `{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/import-only.diff --drawing drawings/DRW-0001.md --task T01` | 0 | 无输出（只改 import 行的旧图迁移放行） |
| C-04 | `{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/undeclared.diff --drawing drawings/DRW-0001.md --task T01` | 2 | 首行 `E_SCOPE_DRIFT src/codist/prd_checks.py:37` |
| C-05 | `{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/owned.diff --drawing tests/fixtures/owners/illegal-writes.md --task T02 --baseline tests/fixtures/owners/head.txt` | 2 | 首行 `E_SCOPE_DECL_INVALID src/codist/ownership.py:0`（声明先判，未被 forbidden 拦） |
| C-06 | `{python} -m unittest tests.test_scope_drift` | 0 | `Ran 30 tests in 0.820s` / `OK`（既有越界用例全在；W-23 的断言按 AC-78 改成“authority 不授予写权”） |
| C-07 | `{python} -m codist.drawing check drawings/DRW-0002.md` | 0 | `pass`；`OWNERS.json` 落盘 33 条；两次 full check 前后 sha256 均为 `A9C29CFC53A13FC6DE5029327A1EC2F8CD0DE086D7658825D3278430FCAE9D4A`（同内容不重写） |
| C-08 | `{python} -m unittest tests.test_owner_handover` | 0 | `Ran 8 tests in 0.041s` / `OK`（两图注册序、6 模块 → 0002、模拟 rev24） |
| C-12 | `{python} -m unittest tests.test_check_registry` | 0 | `Ran 6 tests` / `OK`；缺项集合 = `{checklist, decision, drawing_relations, prd_revision}`（从 `CHECK_MODULES - DELIVERED` 派生），`ownership` 不在其中 |
| C-13 | `{python} -m unittest tests.test_check_registry` | 0 | `Ran 7 tests` / `OK`，**skipped=0**；两条门禁负例改为 `hidden_checker(target)` 显式模拟（`target = sorted(CHECK_MODULES)[0]`），删掉 `skipTest` 分支 |

## 自审（scope_drift）

```
# 全量：a6b5615..HEAD（§5 字面配方，--root 用 a6b5615 的 worktree）
E_OWNER_UNKNOWN dispatch/M1-CLOSE/issue-inventory.md:1
E_SCOPE_DRIFT   docs/HANDOFF-SUPERVISOR.md:19
E_SCOPE_DRIFT   src/codist/drawing.py:44
exit=2

# 只审 T02：1a93ac3..HEAD（1a93ac3 是督导的 T01 复核提交，a6b5615 在它之前）
E_SCOPE_DRIFT src/codist/drawing.py:44
exit=2
```

- 前两条来自督导自己的 `1a93ac3`（T01 复核：`issue-inventory.md`、`HANDOFF-SUPERVISOR.md`），
  不是本任务的改动；`a6b5615` 早于该提交，§5 的“期望 0”在这个基线下不可能成立。
- `src/codist/drawing.py` 是 §3.1 的唯一书面例外（两处 hunk：`from .ownership import write_owners`
  与 `_commit()` 尾部的 `write_owners(block, root=root)`），按 §5 点名。
- C-12 之后多出的一条是 `tests/test_check_registry.py`，属本轮督导书面特批的跨任务例外。
- 把这两个文件排除后重跑：`E_SCOPE_DRIFT` 0 条、退出 0。

## 行数

- `src/codist/scope_drift.py`：539 → 272 行（≤400，净减 267）。
- `src/codist/ownership.py`：779 行（新增；六条规则 + 声明判定 + OWNERS 读写都在这一个模块里）。

## 注册口证据（T01 复核 §5.3）
```
$ {python} -m codist.drawing check --require-checks drawings/DRW-0002.md
E_CHECK_MISSING /schema: --require-checks 要求六项检查齐全：缺 checklist
E_CHECK_MISSING /schema: --require-checks 要求六项检查齐全：缺 decision
E_CHECK_MISSING /schema: --require-checks 要求六项检查齐全：缺 drawing_relations
E_CHECK_MISSING /schema: --require-checks 要求六项检查齐全：缺 prd_revision
exit=2
```

缺项里**不再出现 ownership**；同一证据在
`tests/test_ownership.py::test_registration_reports_missing_ownership_as_present`。
`{python} -m codist.drawing check drawings/DRW-0001.md` 仍为 `pass`（@1 只读兼容）。

## 提交

| 提交 | 内容 |
|---|---|
| `1c851f6` | C-01：`ownership.py` 新建 + `scope_drift` 先拆 |
| `19cb9db` | C-05/C-07：夹具与坏图；`drawing.py` 两处例外；`OWNERS.json` 物化 |
| `8bcbc59` | C-02：五类声明正反例 |
| `239da43` | C-08：两图自检 |
| `9eb0ab9` | C-01：`ownership.py` 排版收敛（行为不变） |
| `9f052c0` | C-01：`modified` 目标路径统一规范化后再比对 |
| `ce5e306` | 本收据与 `proposal-1.md` |
| `80de46b` | C-12：`tests/test_check_registry.py` 派生式断言（督导裁决 A） |
| `120a849` | C-12：去掉多余空行（无行为变化） |

## C-12（督导裁决 2026-10-24）

| 命令 | 退出码 | 输出摘要 |
|---|---|---|
| `{python} -m unittest tests.test_check_registry` | 0 | `Ran 6 tests` / `OK` |
| `{python} -m unittest discover -s tests -t .` | 0 | `Ran 522 tests` / `OK` |
| `{python} -m codist.drawing check drawings/DRW-0002.md` | 0 | `pass` |
| `{python} -m codist.drawing check drawings/DRW-0001.md` | 0 | `pass` |
| `{python} -m codist.plan --check` | 0 | `docs/PROGRESS.md 与派生结果一致` |

改的文件只有 `tests/test_check_registry.py`（督导本轮书面特批的跨任务例外）：
两处断言改为派生集合相等；新增“`ownership` 不在缺项”的正向断言；文件头注释写明。

## C-13（把“缺项即拒”负例从 skip 改成显式模拟）

| 命令 | 退出码 | 输出摘要 |
|---|---|---|
| `{python} -m unittest tests.test_check_registry` | 0 | `Ran 7 tests` / `OK` —— **skipped=0** |
| `{python} -m unittest discover -s tests -t .` | 0 | `Ran 523 tests` / `OK` —— **skipped=0** |
| `{python} -m codist.drawing check drawings/DRW-0002.md` | 0 | `pass` |
| `{python} -m codist.plan --check` | 0 | `docs/PROGRESS.md 与派生结果一致` |

- `hidden_checker(module_name)` 直接 patch `drawing.load_checker`，只让 `target` 缺席；
  `target = sorted(spec.module for spec in drawing.CHECK_MODULES)[0]`，不写死名字。
- 两条负例的缺项集合都断言 `== {target}`；`T07` 落 `drawing_relations`、六项齐全之后
  它们仍然执行，不会静默跳过。
- 新增不模拟的事实测试 `test_checker_derivation_is_self_consistent`：
  `ownership ∈ DELIVERED` 且 `ALL_CHECKERS - DELIVERED == EXPECTED_MISSING`。

## 终局

`{python} -m unittest discover -s tests -t .`：**522 tests / OK**（C-12 之后）。
C-12 之前是 522 tests / 2 failures，两条都来自 `tests/test_check_registry.py` 对
“ownership 检查器缺席”的旧断言；已按裁决改成派生式（见 `proposal-1.md` 末节）。

## OWNERS 幂等证据

同一份 `drawings/DRW-0002.md` 连续两次 full check，`OWNERS.json` 字节完全一致
（sha256 `A9C29CFC…FCAE9D4A`），且“同内容不重写”由 `write_owners` 的字节比较保证；
`tests/test_owner_handover.py::test_materialized_table_matches_the_drawing` 在临时副本里
重新物化，字节与仓库中的 `OWNERS.json` 相同。
