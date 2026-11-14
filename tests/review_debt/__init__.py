"""``tests.review_debt`` 包：T01 的 red 探针（镜像 ``review_debt`` 的符号）。

目录里的模块**故意不叫** ``test_*.py``：全量 ``unittest discover`` 不会收集它们，
只有 C-01 / C-05 用完整模块路径显式执行。这样做是因为图里把两条 red 步骤写死成
``expect_exit=1``（见 ``drawings/DRW-0019.md`` T01 steps 1/5）：它们记录的是
“施工前 ``open_p2`` / ``closure_gate`` 尚不存在”的缺口，不是常驻回归。
真正的 green 判据在 ``tests/test_findings.py`` 与 ``tests/test_review_closure.py``。
"""
