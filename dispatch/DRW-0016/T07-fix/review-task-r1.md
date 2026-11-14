# DRW-0016 / T07-fix 自评审 r1（只读，不跑测试套件）

你是本仓施工轮的**只读评审者**。工作区 `F:\codist`。请按下面的合同逐条审查，给出
P0/P1/P2 计数与逐条 `file:line` 证据。**不要修改任何文件，不要运行测试套件**
（`py -m unittest ...` / `discover` 会挂死）；只读源码、测试、夹具、证据与图纸。

## 本轮背景（只核对，不复述）

图纸 `drawings/DRW-0016.md` 的 T07/C-01 写死：

```
C-01 red  py -m unittest tests.review.main.probe   expect_exit = 1
expect: AssertionError: test_c1 期待 custom 被拒，review#main 尚未实现，AC-152/c1
```

T07 实现已在上一轮完成并通过评审（`src/codist/review.py`、`src/codist/review_schema.py`、
`tests/test_m6_review.py` 不再改动）。本轮只把 `tests/review/main/probe.py` 从“实现后转绿”
改成仓库既定的**红色收据**形态（见 `tests/review_debt/open_p2.py`、`tests/plan/check.py`、
`tests/doctor/rules_check.py`）：先真实调用被测对象，再**无条件** `self.fail(...)` 记录
“施工前这条能力尚不存在”。`closure_model.py:290-318` 只对“同命令 + expect_exit=0”的
绿灯配对放行，T07 没有这条配对，所以 C-01 必须保持 exit 1。

## 被评审对象

| 范围 | 路径 |
|---|---|
| 本轮唯一改动 | `tests/review/main/probe.py` |
| 只读对照（不得改） | `src/codist/review.py`、`src/codist/review_schema.py`、`tests/test_m6_review.py` |
| 证据 | `dispatch/DRW-0016/T07-fix/run/01-red.out` … `04-unittest-all.out`、`run/gates.log`、`run/_gate.py` |
| 合同出处 | `drawings/DRW-0016.md`（T07 机器块）、`src/codist/closure_model.py:290-318`、`AGENTS.md`、`docs/DISPATCH-TEMPLATE.md` |

## 必须逐条回答（每条都要给证据）

1. **探针是否是“红色收据”而不是回归断言**：`probe.py` 结尾是否**无条件** `self.fail(...)`？
   有没有 `skipTest`、条件分支把失败吞掉、或“实现存在就转绿”的写法？
   失败文案是否与图纸 `expect` 逐字一致（含 `尚未实现`、`AC-152/c1`）？
2. **真实调用是否保留且方向正确**：在 `self.fail` 之前，是否真的调用了
   `codist.review.main`（而不是只读常量/自造对象）？前置断言是否与
   `tests/test_m6_review.py` 的 c1/c2/c3 合同一致（custom 被拒且非零、drawing 进入检查、
   写制品被拒且制品字节不变）？这些断言当前是否真能通过（读证据 01 的失败位置，
   失败必须落在 `self.fail(RECEIPT)` 而不是更早的断言）？
3. **没有 review 模块时仍可读**：`_review()` 在 `codist.review` 缺失时是否抛
   `AssertionError`（不是 `ImportError`/Traceback），文案是否仍点名 `尚未实现`？
4. **docstring 是否写清合同**：是否写明“本探针永远 exit 1、是实现前的缺口收据、不是
   回归断言”，并指向 `tests/test_m6_review.py::ReviewEntry`？是否保留
   `tests.review.main.probe` ↔ `review#main` 的镜像路径说明？
5. **证据口径**：`run/01b-red.out`（最终代码；`01-red.out` 是编辑中途的同一命令收据，
   `gates.log` 有 ANNOTATION 说明）的退出是否为 1、stderr 首行失败是否为
   `AssertionError: test_c1 期待 custom 被拒，review#main 尚未实现，AC-152/c1`；
   02/03/04 是否 exit 0；04 的 `Ran` 数是否 2749/2750 且末行 `OK`？
   `run/gates.log` 的每行 sha256 是否与对应 `.out` 字节一致？
6. **范围纪律**：本轮是否只改 `tests/review/main/probe.py` 与
   `dispatch/DRW-0016/T07-fix/`？有没有碰 `src/`、`tests/test_m6_review.py`、`prd/`、
   `arch/`、`drawings/`、`ledger/`、`reviews/`？有没有对真实仓库根跑
   `codist.closure check`？

## 额外检查（发现即报，不要求穷举）

- `probe.py` 的真实调用是否依赖绝对路径/当前工作目录，换 cwd 后会不会误报
  （`ROOT` 由 `__file__` 定位；`--artifact` 是仓库相对 POSIX 路径，`--root` 是夹具绝对路径）。
- 探针里的常量（`FIXTURES`、`RECEIPT`）是否只有一处权威，有没有与图纸/实现重复字面量
  漂移的风险。
- 探针失败输出是否只含一条 `AssertionError` 收据，没有被 `assertEqual` 的 diff 噪声
  淹没（评审只需判断形状，不必吹毛求疵）。
- 全量套件不发现 `probe.py`（默认 pattern `test*.py`），因此 C-01 的 red 不会拖红 04；
  核对 `04-unittest-all.out` 是否确实如此。

## 输出格式（严格）

先给一行计数：

```
P0=<n> P1=<n> P2=<n>
```

然后逐条：

```
[P0|P1|P2] <一句话结论>
  file:line
  证据：<读到的代码/契约原文>
  影响：<哪条 REQ/AC、图纸步骤或收口判据会坏>
  修法：<最小修复>
```

没有发现也要写 `P0=0 P1=0 P2=0` 并列出你核对过的关键行。不要复述收据里的自述，
只信源码与合同原文。
