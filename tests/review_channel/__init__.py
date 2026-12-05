"""``tests.review_channel`` 包：T02 的 red 探针（镜像 ``review_channel`` 的符号）。

目录里的模块**故意不叫** ``test_*.py``：全量 ``unittest discover`` 不会收集它们；
只有 C-01 / C-03 / C-05 用完整模块路径显式执行。这样做的理由是图纸把三条 red 步骤
写死成 ``expect_exit=1``（见 ``drawings/DRW-0019.md`` T02 steps 1/3/5）：它们记录的是
“施工轮之前/实现之外的那条缺口”，不是常驻回归；真正的 green 判据在
``tests/test_review_channel.py`` 的 ``Channel`` / ``Reuse`` / ``Backoff``。
"""
