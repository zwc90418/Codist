"""测试包：把 ``src`` 放进 ``sys.path``，未安装也能离线跑。

用法（仓库根目录）::

    {python} -m unittest discover -s tests -t . -v
"""

import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
