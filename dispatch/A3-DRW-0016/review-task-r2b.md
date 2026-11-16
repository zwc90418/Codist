# DRW-0016 rev5 r2（只核对 r1 的 1 条 P2）

只读，不跑测试/命令，不改文件。仓库 `F:\codist`。

r1 finding：F4 的三条 wiring 负例绑错测试（P2）。本轮已改：
- W-22 `drawings/DRW-0016.md` → `tests.review_rubric.arch_macro.probe`，探针内部用
  `review_rubric.arch_macro` 断言缺 macro 被拒并点名 `/coverage/lines/macro`；
- W-24 → `tests.test_m6_review.MilestoneReview.test_c4`；
- W-25 → `tests.test_m6_review.DrawingReview.test_c2`。

请只读这 4 个文件的相关段：`drawings/DRW-0016.md`（W-22/W-24/W-25）、
`tests/review_rubric/arch_macro/probe.py`、`tests/test_m6_review.py`
（MilestoneReview.test_c4 与 DrawingReview.test_c2）。核对：
1. 三条命令的方法真实存在；
2. 每条测试内部断言确实是 `negative_case` 声明的业务判定；
3. 没有新增未登记码、没有删改既有断言；
4. `confirmation.drawing_hash` 是否等于重算值 `30f834ac…`（只读图纸确认，不必全仓库扫）。

输出：
```
VERDICT: pass|changes-requested
P0=n P1=n P2=n P3=n
## Findings
（没有就 none）
## r1 三条复核
1. …
2. …
3. …
```
