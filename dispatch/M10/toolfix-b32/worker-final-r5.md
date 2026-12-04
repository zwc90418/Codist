**B32 F-06 已修复。** 生产代码仅替换了 [supervisor_bundle.py:259](F:/codist/src/codist/supervisor_bundle.py:259)，文件仍为 400 行。缺 `ca-*` 时，守卫按需验签读取孤立 `bl-*`，核对派工身份，并在扫描前拒绝带累计标记、身份不符或无法验签的记录。四类普通派工仍能正常发布真实 delta，各触发一次评审。

修复前 11 个新增子例按预期失败。修复后 bundle **25 项**、state **7 项**全部通过。ARCH 检查退出 0，保留既有告警。T02 五个冻结文件、累计 bundle 和 diff 的前后验包输出逐字节一致。

[施工说明与原始证据](F:/codist/dispatch/M10/toolfix-b32/implementation-r5.md)。本工作区 Git 零写入，未启动督导、运行全仓套件、自评审或创建 `report.md`。