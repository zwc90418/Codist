"""测试包：把 ``src`` 放进 ``sys.path``，未安装也能离线跑。

用法（仓库根目录）::

    {python} -m unittest discover -s tests -t . -v
"""

import os
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

# 这是测试隔离，不是产品行为（D-CH19）：
# 在任何测试用例导入前清空操作员会话注入的 DSH_* 环境变量，
# 防止测试进程或子进程把假唤醒推给操作员的真实 DSH 会话。
for _dsh_key in ("DSH_WEB_URL", "DSH_HOME", "DSH_SESSION_ID"):
    os.environ.pop(_dsh_key, None)
del _dsh_key
