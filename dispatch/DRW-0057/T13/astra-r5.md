verdict: fail

**R4 #2 原例已闭环。** 对单独声明的 `order/cfg.json/`，`src/codist/waiver_snapshot.py:70` 现在会把已有文件 `order/cfg.json` 本体纳入锁集，执行时由 `src/codist/closure.py:641` 拒绝写入。`tests/test_m10_waiver.py:1441` 单独锁定了这个反例。`tests/test_m10_waiver.py:1463` 的端到端用例则混入了父目录 `order`，其拒绝结果不能单独归因于尾斜杠修复。

**P1 · #2 仍有同类反例：Windows 短文件名别名。** 在快照副本所在卷启用 8.3 短名、已有普通文件具有短名别名时，若 `workspace` 仅以该短名加 `/` 声明，`src/codist/waiver_snapshot.py:71` 比较的是声明字符串与快照长文件名；去尾斜杠和大小写折叠都不能让二者相等，文件不会入锁。执行侧 `src/codist/closure.py:627` 却解析实际路径，`src/codist/closure.py:633` 允许写入该声明所指的文件本体。因此单命令内暂改并恢复仍可能不触发拒写，事后复扫也看不到差异。建议在副本上按同一套实际路径身份计算可写集与锁集，或在执行前拒绝此类别名声明。

本轮只读，未运行测试或门禁；C-47～C-49 仍为施工方自证。T12 #7 按裁定单列记债，不计入本判定。