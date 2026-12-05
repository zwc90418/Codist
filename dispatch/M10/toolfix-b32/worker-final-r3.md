B32 F-06 已修复。`ca-*` 签发要求已验签的 baseline 带有匹配摘要，采纳也要求内存 producer 带有同一标记。非法摘要在恢复 baseline 前按 `/bundle_sha256` 拒绝。

红测记录了 4 个预期失败。修复后 bundle 21 项、state 7 项全部通过。源码保持 400 行，净增 0 行。ARCH 检查退出 0，输出 4 条告警。

T02 冻结五文件、bundle 和 diff 的施工前后哈希完全一致。仓库 Git 写入 0 次。

[交付记录与原始证据](F:/codist/dispatch/M10/toolfix-b32/implementation-r3.md)