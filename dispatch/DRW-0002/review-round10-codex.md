# 第 10 轮 codex 审查（T06 R6 修后验收）——能收

> 摘录 codex 最终答复；日志全文在仓库外 `codist-dryrun/review-round10-codex.log`。

本轮未发现 p1、p2；发现 1 条 p3 收据描述错误。

**p3 — [receipt.md:428](/F:/codist/dispatch/DRW-0002/T06/receipt.md:428)**：F2 写“四种组合修前全 0 命中”不实；基线中的 `%A%-%B%`、`$A$B` 已会报。建议区分“修复漏报”和“保留回归对照”，不影响当前实现验收。

最小复现（PowerShell，只读）：

```powershell
@'
import subprocess
from pathlib import Path
from unittest.mock import patch
source = subprocess.check_output(
    ['git', 'show', '3156001:src/codist/portability.py'],
    text=True, encoding='utf-8')
exec(source.rsplit('if __name__ ==', 1)[0])
with patch.object(Path, 'read_text', return_value='password=%A%-%B%'):
    print([f.code for f in _scan(Path('.'), 'docs/probe.txt')])
'@ | & E:\python\python.exe -B -X utf8 -
```

实际输出 `['E_PORT_SECRET']`。

其余验收结果：

- **F1**：六种指定形状全部符合预期，`credential_state` 与 doctor 一致；canonical 提前返回已删除，未转移到其他分支。
- **F2**：四种组合均报，五种单占位均不报；输出不回显值。旧反例未发现回退。
- **F3／计数**：9 条豁免、0 unused；冻结 **69 处／13 文件**，secret/path/hostname＝**48/18/3**。表中只改 rev22 的 reason。
- **范围／收据**：六个改动文件均属授权范围；`dsh_bridge.py` 只动凭据状态辅助函数。scope 自审复现 **1／4／3 条**，过滤已点名路径后均为 0。doctor／portability 为 **160／324 行**。
- **运行**：`--all`、仓库夹具 doctor、ledger verify 均退出 0；C-05 退出 2、命中 6 处。
- **验证限制**：发现 **702 条测试**，实际执行 **13 条只读测试，全部通过、0 skip**；未执行会写临时文件的全量测试。两图完整校验及 plan 比对通过，但在内存中抑制了写锁和注册落盘，不能宣称原命令已执行成功。

全程未修改文件、未联网、未读取真实凭据、未提交 Git。

能收；p1 清单：无。
tokens used
95,783
本轮未发现 p1、p2；发现 1 条 p3 收据描述错误。

**p3 — [receipt.md:428](/F:/codist/dispatch/DRW-0002/T06/receipt.md:428)**：F2 写“四种组合修前全 0 命中”不实；基线中的 `%A%-%B%`、`$A$B` 已会报。建议区分“修复漏报”和“保留回归对照”，不影响当前实现验收。

最小复现（PowerShell，只读）：

```powershell
@'
import subprocess
from pathlib import Path
from unittest.mock import patch
source = subprocess.check_output(
    ['git', 'show', '3156001:src/codist/portability.py'],
    text=True, encoding='utf-8')
exec(source.rsplit('if __name__ ==', 1)[0])
with patch.object(Path, 'read_text', return_value='password=%A%-%B%'):
    print([f.code for f in _scan(Path('.'), 'docs/probe.txt')])
'@ | & E:\python\python.exe -B -X utf8 -
```

实际输出 `['E_PORT_SECRET']`。

其余验收结果：

- **F1**：六种指定形状全部符合预期，`credential_state` 与 doctor 一致；canonical 提前返回已删除，未转移到其他分支。
- **F2**：四种组合均报，五种单占位均不报；输出不回显值。旧反例未发现回退。
- **F3／计数**：9 条豁免、0 unused；冻结 **69 处／13 文件**，secret/path/hostname＝**48/18/3**。表中只改 rev22 的 reason。
- **范围／收据**：六个改动文件均属授权范围；`dsh_bridge.py` 只动凭据状态辅助函数。scope 自审复现 **1／4／3 条**，过滤已点名路径后均为 0。doctor／portability 为 **160／324 行**。
- **运行**：`--all`、仓库夹具 doctor、ledger verify 均退出 0；C-05 退出 2、命中 6 处。
- **验证限制**：发现 **702 条测试**，实际执行 **13 条只读测试，全部通过、0 skip**；未执行会写临时文件的全量测试。两图完整校验及 plan 比对通过，但在内存中抑制了写锁和注册落盘，不能宣称原命令已执行成功。

全程未修改文件、未联网、未读取真实凭据、未提交 Git。

能收；p1 清单：无。
