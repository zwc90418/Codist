# M1 收尾 · 第一批（DRW-0001 rev22）轮收口

> 结论：**待第二、三路评审返回后补齐**。当前状态：rev22 已注册（seq 39），五条施工提交经反向判全部为 0，全量 433 测试通过，干净 archive 里同样通过（4 skip，见下）。

## 1. 判据实测（§5 第 1–4 条）

| # | 判据 | 实测 |
|---|---|---|
| 1 | 全量测试通过，新增 ≥ 40 条 | `python -m unittest discover -s tests -t .` → **Ran 433 tests, OK**（rev21 的 400 → 433，**新增 33**） |
| 2 | 五道门禁 + 图纸校验全 0 | prd=0、sources=0、milestones=0、plan=0、drawing=0 |
| 3 | 干净克隆里 1–2 仍全绿 | `git archive HEAD` 到临时目录：**433 tests, OK (skipped=4)**；五道门禁 + `ledger verify --full` 全 0 |
| 4 | 每个修复提交经 `scope_drift` 判 0 | 见 §2，五条全 0 |

### 判据 1 的缺口：新增 33 条 < 40 条

新增测试：`test_capability_table`(6) + `test_ledger_busy`(6) + `test_scope_drift_rev22`(8) + `test_dsh_bridge_rev22`(9) + `test_scope_reverse`(4) = **33**。

差 7 条。rev22 的合同只点名了这些收据（C-05/C-07/C-13/C-14/C-15/C-16/C-17/C-18），多写的测试不在合同里，属于"为凑数而写"。**这一条需要操作员裁决**：要么给 rev22 补 7 条合同内断言（例如 `.gitignore` 撤行的分支收据），要么把判据 1 的数字按"合同要求的收据数"重算。

## 2. 反向判（§5 第 4 条，C-17）

`dispatch/DRW-0001/T03/rev22-commits.txt`：

| 提交 | 任务 | 判定 |
|---|---|---|
| `87f6734` | T01 | 0 |
| `64da722` | T04 | 0 |
| `1380af4` | T05 | 0 |
| `53d2188` | T06 | 0 |
| `9621f38` | T07 | 0 |

T03 自己的两个提交（`e615eac` 注册、`b097631`/`cf6bf27` 收据）不在清单里：它们改的是 `drawings/**` 与 `ledger/current.jsonl`，命中的是 `forbidden`——那是"图纸只能走签名流程改"这条禁区的执行结果，不是越界。理由写进清单注释与 T03 回执。

## 3. 干净检出里的 4 条 skip

`tests/test_scope_reverse.py` 要读 `git show`。`git archive` 出来的目录没有 `.git`，四个用例 `skipTest`。**skip 不是 pass**：C-17 的证据在带 `.git` 的仓库里跑出的那份输出（§2），以及 `dispatch/DRW-0001/T03/r3/README.md`。

## 4. 评审

| 路 | 会话 | 状态 |
|---|---|---|
| A（第一稿） | `session-153216df…` | 不能收，10 条 p1 → `review-rev22/independent-a.md` |
| B（第一稿） | `session-8ad4cd9e…` | 不能收，7 条 p1 → `review-rev22/independent-b.md` |
| codex（第一稿） | `gpt-6.1-sol` | 不能收，4 条 p1 → 见 `dry-run.md` §rev22 |
| C（修订稿） | `session-30c2efe6…` | 运行中 |
| D（修订稿） | `session-3924e855…` | 运行中 |
| codex（修订稿） | `gpt-6.1-sol` | **未能完成**：只读沙箱建不了临时目录（213 条 ERROR 全是 `No usable temporary directory`），其结论只覆盖第一稿 |

codex 那一路在修订稿上没有可用的机械基线，只作参考，不能当"能收"的依据。
