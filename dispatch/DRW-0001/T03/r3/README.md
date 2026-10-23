# T03 实现记录（DRW-0001 rev22）

> 结论：**rev22 注册（seq 39）、干跑记录、反向判提交（C-17）都已完成。五个施工提交全部判 0。**

## 1. 身份与参数

| 项 | 值 |
|---|---|
| 图纸 | `DRW-0001` **rev22**，`drawing_hash = c9c0b13f4d65d1a1e7107dc090d58cf387fddec3cd32d8eadbe96eeb6c49b2a9` |
| 账本 | seq 39 `drawing.validated` rev22 |
| PRD | 仍钉 rev8 `38f4e15c…` |
| 提交 | `e615eac`（注册 + 干跑）+ `b097631` / `cf6bf27`（反向判收据） |

## 2. 交付

### D-02 不碰别人的文件

rev21 的 T03 改了两个不属于自己的文件。rev22 的处置是**声明 + 自证不碰**，不是替属主撤销：

- `tests/test_cli_exit.py` → T06 重做（`53d2188`，保留 `missing_ok` 并说明理由）
- `tests/test_plan_segments.py` → T04 正式裁定保留白名单项（`64da722`）
- T03 自己的提交 `e615eac` 不含这两个文件；`tests/test_scope_reverse.py::test_listed_commits_do_not_touch_other_owners_files` 钉住这条。

### D-03 反向判提交（C-17）

`dispatch/DRW-0001/T03/rev22-commits.txt` 登记五个施工提交：

```
87f6734 T01
64da722 T04
1380af4 T05
53d2188 T06
9621f38 T07
```

`tests/test_scope_reverse.py` 逐条跑 `git show --format= --no-ext-diff --no-renames <sha> --`，
把纯 unified diff 喂给 `scope_drift.judge`，全部判 0。

**为什么 T03 的注册提交 `e615eac` 不在清单里**：它改的是 `drawings/DRW-0001.md`、`drawings/*.json` 与 `ledger/current.jsonl`，命中的是 `forbidden`（`drawings/**`）——那是"图纸只能走签名流程改"这条禁区的执行结果，不是越界。把它列进去等于要求禁区对图纸自己开例外。

### D-04 dry-run 记录

`dispatch/DRW-0001/dry-run.md` 的 §rev22 干跑。REQ-44 的机器门禁还没实现（归 `DRW-0002`），这条只交付记录本身。

## 3. 收据实跑

```
$env:PYTHONPATH='src'
python -m unittest tests.test_scope_reverse                       → Ran 4 tests, OK
python -m unittest tests.test_ledger_e2e tests.test_plan_segments tests.test_cli_exit  → OK
python -m codist.drawing check drawings/DRW-0001.md                → pass（退出 0）
python -m codist.drawing check drawings/DRW-0001.md --stage list   → pass
python -m unittest discover -s tests -t .                          → Ran 433 tests, OK
```

干净副本（`git archive HEAD`，无 `ledger/HEAD.json`）：

```
python -m unittest discover -s tests -t .   → Ran 433 tests, OK (skipped=4)
prd / sources / milestones / plan / drawing / ledger verify --full → 全 0
```

那 4 条 skip 是 `tests/test_scope_reverse.py`：反向判提交要读 `git show`，干净 archive 里没有 `.git`。

## 4. 债务

| 债务 | 依据 |
|---|---|
| 反向判只覆盖"按任务拆开"的五个施工提交，注册提交按禁区排除 | 见 §2 |
| 文件级白名单项保留 | 由 T04 裁定 |
| `Ledger` 仍 21 个方法 > `type_members=15` | T01 r5 的 p2 |
