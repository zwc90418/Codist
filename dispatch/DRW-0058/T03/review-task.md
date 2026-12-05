# DRW-0058/T03 评审任务（AC-228 c1–c3）

只读评审。不改文件、不写 Git、不碰账本。允许 `git diff`、`git show`、读文件、纯内存调用、跑单个用例。
**按图纸判，不按施工报告判**：报告在 `dispatch/DRW-0058/T03/report.md`，可用它定位，但它不是证据。

## 对象

`git status` 里的未提交改动（本任务应当只碰这三处 + 一个新测试）：
`src/codist/cross_dispatch_prior.py`（新建）、`src/codist/dispatch.py`、`src/codist/submit.py`、`tests/test_m10_cross_dispatch.py`（新建）。

图纸：`drawings/DRW-0058.md` 的 `T03` 段（`steps`、`deliverables` D-15..D-18、`must_not`）。
PRD：`prd/PRD-0001.md` 的 `REQ-202` 与 `AC-228`（`c1`/`c2`/`c3` 三条 case）。

## 判据

**A. c1 选最近报告**：新派发是否由**工具**判定「同任务最近一份已落盘报告」，绑定四元组
`(报告路径, report_sha256, dispatch_id, round)` 是否精确；已落盘报告是否**零字节改动**（前后 sha256 相同）；
`code` 三栏与 `exits[]` 语义是否未变。反例：把最新报告改一个字节 → 必须被发现。

**B. c2 拒更早**：显式指定同任务**更早**报告是否被 `E_FIELD_OUT_OF_RANGE` 拒绝，消息是否点出工具判定的最近报告；
零报告写入。

**C. c3 拒跳轮**：两种跳轮（同派发内跳轮、跨派发跳过已落盘中间轮次）是否都被 `E_REVIEW_RECORD_STALE` 拒绝，报告只读不变。

**D. 边界与行数**：`src/codist/cross_dispatch_prior.py` ≤400 行；`dispatch.py` ≤799（净增 ≤+8）；
`submit.py` ≤726（净增 ≤+6）；**`src/codist/review*.py` 一个字节都不许动**（并行图写集）。

**E. 没有靠削断言换绿**：新建测试是否真跑真实文件与真实事件（不是 mock 掉选报告那一层）；
是否覆盖三条 case 的**正例与反例**；`skipTest`/`expectedFailure`/恒真断言必须为 0。

**F. 判据命令实跑**（三条都必须 exit 0）：
```
python -X utf8 -m unittest tests.test_m10_cross_dispatch.CrossDispatch.test_accept_latest_persisted_same_task_report
python -X utf8 -m unittest tests.test_m10_cross_dispatch.CrossDispatch.test_reject_explicit_older_report
python -X utf8 -m unittest tests.test_m10_cross_dispatch.CrossDispatch.test_reject_skipped_intermediate_round
```

**G. 不许伪造**：报告里声称的每条变异证据（改坏 → 红 → 改回）是否能在 `dispatch/DRW-0058/T03/` 或 `run/` 找到对应输出；
找不到就按「未证明」判。

## 交回

逐条结论 + `文件:行` 证据；不通过给**最小修法**。最后一行 `VERDICT: pass | fail`，fail 时列 P0/P1（P2 单列）。
