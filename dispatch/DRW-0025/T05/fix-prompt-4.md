<!-- preflight: task=DRW-0025/T05 drawing=DRW-0025 stage=build write=src/codist/supervisor_wake.py,tests/test_supervisor_wake.py -->

# 裁定 R6（T05）：P1-1 的最后两个缺口（四方必须齐、`actual_exit` 必须唯一）

复审 r4：`P1-2 已关闭`；`P1-1` 还差两点（`dispatch/DRW-0025/T05/review-r4.md`）：

1. **"合并后非空"不等于三方一致**：只缺 `gates.log` 那一行（其余 `.out`/报告/收据都在且一致）仍会放行；
   收据条目缺失时调用方传 `None` 又跳过收据比对。
   改成：**四方各自存在且逐一对齐** —— `.out` 的 `actual_exit`、`report.md` 的对应行、`gates.log` 的调用行、
   收据里的条目；**任一缺失或不等** → `red_evidence_missing`（不许"至少有一个"）。
2. **`actual_exit` 不唯一时被忽略**：头里同时出现 `actual_exit: 1` 与 `actual_exit: invalid`，
   第二行解析失败被跳过。改成：`.out` 头部只要出现**多于一处** `actual_exit:` 就一律拒收（解析失败也算一处）。

补两条用例：缺 `gates.log` 行 → 拒绝；`actual_exit` 出现两次（其一非法）→ 拒绝。

## 验收

```
py -X utf8 -m unittest tests.test_supervisor_wake tests.test_supervisor_loop
py -X utf8 -m codist.arch check arch/ARCH-0001.md
```
两条 `exit=0`；证据 `run/39..41-*.out`；`report.md` 追加「评审 R4 处置」。仍不发起自评审。
