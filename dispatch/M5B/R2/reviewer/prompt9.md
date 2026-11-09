# 评审任务：DRW-0017 / M5B R2（第 9 轮，收口后校验 RV-18 / RV-19）

独立评审（codex `gpt-6-astra`, reasoning high）。**不要执行任何测试套件**（本机在 codex
命令通道跑 `python -m unittest` 会挂死）；只读文件、只写
`reviews/DRW-0017.rev1.review.r9.json` 与 `.md`。

## 事实

M5B 已收口（`milestone.closed` seq218）。收口后 worker 的 r8 评审发现：
- RV-18（p2）：`kind=test` 的畸形 ref（None/123/{}）在 full/direct 入口抛 `AttributeError`；
- RV-19（p1）：M5B 关闭后 `tests/test_next_stage.py` 仍固定断言 M5B，全量回归红。

督导处置（本轮校验对象）：
1. `src/codist/drawing_checks.py`：`_test_target_ok` 增加非字符串/空 ref 的结构化拒绝
   （`E_DELIVERABLE_INDEX`），不再把畸形值传进 `_test_ref_parts`。
2. `tests/test_m5b_checks.py`：新增 RV-18 的 2 条测试（full/direct 两入口）。
3. `tests/test_next_stage.py`：真实根阶段断言从 M5B 改为 M6（M5B 收口后的真实状态），
   并断言 `DRW-0016/T01`。
4. `dispatch/M5B/R2/T01/full-suite-postclosure.log`：`Ran 2474 tests … OK`（督导实跑）。
5. `reviews/DRW-0017.rev1.review.r8.json` 是上一轮（fail，仅 RV-18/RV-19）。

## 判什么

- RV-18 是否 fixed（三态 + 证据）；确认畸形 ref 在 `_test_target_ok` 与真实入口都只出
  finding、不抛异常；原有 RV-15/16/17 的路径链行为未被削弱。
- RV-19 是否 fixed：测试是否与 M5B 已收口的真实状态一致，且没有为了变绿删断言/放宽。
- 是否引入新 p0/p1。若没有，`conclusion="pass"`、counts 全 0。

## 输出

`r9.json`：形状同 r8（`previous` = r8，`dispositions` 含 RV-18/19），
`artifact.hash` 仍 `fb9ca2444421746df4b1ebfe6677b6779ffac50aee652dd12acbcd83dcf6af9c`。
`r9.md` 结论先行；通过则末尾写“M5B 收口后状态可接受”。
不要写反斜杠转义串。
