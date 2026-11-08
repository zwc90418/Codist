"""别名入口：DRW-0016/T06 的通道④回归用例落在 ``tests/test_audit_impact_channel.py``
（图纸 D-02 声明的文件名与 ``W-15`` 的 e2e 都按这个名字找）。

本文件只为 ``python -m unittest discover -s tests -p "test_arch_impact*.py" -t .``
这一口径也能覆盖到同一批用例而存在：它把收集委托给 canonical 模块，不复制判据、
不新增断言。

不能再用 ``import *``：那会让同一批 TestCase 以本模块的名字再被 discover 收一遍，
同一批 id 出现两次，``tests.test_baseline_gate`` 的唯一性判据会直接拒。这里用
``load_tests`` 按 pattern 让位——全量发现（``test_*.py``）时 canonical 文件已经收了
这一批，本文件返回空；只按 ``test_arch_impact*.py`` 找时，本文件把 canonical 的
用例转发出来。
"""

from __future__ import annotations

import fnmatch

from tests import test_audit_impact_channel as _canonical

_ALIAS = "test_arch_impact_channel.py"
_CANONICAL = "test_audit_impact_channel.py"


def load_tests(loader, tests, pattern):
    if pattern and fnmatch.fnmatch(_ALIAS, pattern) and fnmatch.fnmatch(_CANONICAL, pattern):
        return tests
    return loader.loadTestsFromModule(_canonical)
