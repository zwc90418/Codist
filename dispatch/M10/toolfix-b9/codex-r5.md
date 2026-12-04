七项修复已完成。每项变异都触发了对应断言，恢复源码后复验通过。命令、失败测试名和恢复结果已写入 [report-r5.md](/F:/codist/dispatch/M10/toolfix-b9/report-r5.md)。

注册相关 102 例、图纸 110 例、里程碑 50 例、授权 23 例全部通过。ARCH 检查退出 0，图纸 full 检查通过，`git diff --check` 退出 0。

督导套件首次额外失败一项注册表恢复测试。隔离复跑后，26 个失败和 2 个错误与基线逐条同序一致。为满足 ARCH 层级门禁，撤销解析定义在账本域层，由 `grant.py` 和 `supervisor_queue.py` 共用。

STATUS: done