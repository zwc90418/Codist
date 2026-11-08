"""别名入口：DRW-0016/T06 的通道④回归用例落在 ``tests/test_audit_impact_channel.py``
（图纸 D-02 声明的文件名与 ``W-15`` 的 e2e 都按这个名字找）。

本文件只为 ``python -m unittest discover -s tests -p "test_arch_impact*.py" -t .``
这一口径也能覆盖到同一批用例而存在：它 ``import *`` 同一组 TestCase，不复制判据、
不新增断言。两条命令跑的是同一份测试。
"""

from tests.test_audit_impact_channel import *  # noqa: F401,F403
