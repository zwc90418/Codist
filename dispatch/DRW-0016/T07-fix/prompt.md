# DRW-0016 / T07-fix：把 C-01 的 red 探针改成「红色收据」形态

你是本仓施工 worker。工作区 `F:\codist`（Windows，Python 3.12，只用标准库）。
本轮**只改一个文件**：`tests/review/main/probe.py`。T07 的实现在上一轮已经完成并通过评审
（`src/codist/review.py`、`review_schema.py`、`tests/test_m6_review.py` 都在），本轮不碰它们。

## 一、问题（我实测）

图纸 `drawings/DRW-0016.md` 的 T07/C-01 写死：

```
C-01 red  py -m unittest tests.review.main.probe   expect_exit = 1
expect: AssertionError: test_c1 期待 custom 被拒，review#main 尚未实现，AC-152/c1
```

但现在 `py -m unittest tests.review.main.probe` **exit 0**——上一轮把它写成了"实现后转绿"的回归测试。

`closure_model.py:290-318` 的规则是：red 步骤的实际退出与期望不符时，**只有**同一任务里存在
**同一条命令 + expect_exit=0** 的绿灯配对才放行（记 `red_control_flipped` / `pair_id`）；
T07 没有这条配对，所以 C-01 会变成收口缺口。仓库的既定形态是"红色收据"（见
`tests/review_debt/open_p2.py` 与 `tests/plan/check.py` 的 docstring）：探针先真实调用被测对象，
再**无条件** `self.fail(...)`，用失败信息记录"施工前这条能力尚不存在"。

## 二、要做的

把 `tests/review/main/probe.py` 改成红色收据形态：

1. 保留它对真实对象的调用与前置断言（没有 review 模块时仍给可读的 `AssertionError`；
   有模块时先做几条真实调用，例如 `check --type custom` 被拒、`check --type drawing` 进入）；
2. 结尾用 `self.fail("test_c1 期待 custom 被拒，review#main 尚未实现，AC-152/c1")` 收口，
   docstring 写清"本探针永远 exit 1，是实现前的缺口收据，不是回归断言；实现后的回归在
   `tests/test_m6_review.py::ReviewEntry`"；
3. 不改 `tests/test_m6_review.py`（那四条是真断言，必须保持绿）；
4. 不改图纸、不改 `src/`。

## 三、证据（`> dispatch/DRW-0016/T07-fix/run/NN-*.out 2>&1`，追加 `gates.log`）

```bat
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
py -m unittest tests.review.main.probe                     > run/01-red.out 2>&1
py -m unittest tests.test_m6_review.ReviewEntry            > run/02-entry.out 2>&1
py -m codist.review check --type drawing --root tests/fixtures/review/drawing > run/03-check.out 2>&1
py -m unittest discover -s tests -t .                      > run/04-unittest-all.out 2>&1
```

口径：01 **exit 1**，stderr 里能看到 `尚未实现` 与 `AC-152/c1`；02/03/04 全 exit 0
（04 的 `Ran` 数应为 2749 或 2750，末行 `OK`）。

## 四、硬规矩

1. 只写 `tests/review/main/probe.py` 与 `dispatch/DRW-0016/T07-fix/`。
2. 不 Git；不碰 `src/`、`tests/test_m6_review.py`、`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`。
3. 报告只能在评审产物落盘后写；`report.md` 首行 `STATUS: done`；卡住写 `blocked.md`。
4. 自评审一轮起（`review-task-r1.md` → `codex-r1.md`），到 0 P0/P1/P2。

## 五、回执

`dispatch/DRW-0016/T07-fix/report.md`：结论、四条证据的退出码、全量 `Ran/OK`、评审计数、
`probe.py` 的改动摘要（file:line）。写完给督导发：
`py scripts/send_session.py --session-id session-5e9d7bf4-5488-4182-b7fd-4454d82028e6 --text "DRW-0016/T07-fix done: dispatch/DRW-0016/T07-fix/report.md"`
