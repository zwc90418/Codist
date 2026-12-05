toolfix-b9 r3 已完成。ARCH 和 PRD 的新注册共用持锁事务，账本拒绝四类无许可的注册追加。图纸日期一致性和 Windows 签稿的 CRLF 保留已修复。

C-1 至 C-10 全部通过。8 条变异均触发预期失败，其中 5 条覆盖新模块。棘轮回归 19/19 通过。禁写路径无变更，未提交。

drawing/milestones 迁移留给 r4。迁移前，这两条生产路径的新注册会被账本拒绝，相关正例通过显式临时账本夹具验证。

[施工报告](F:/codist/dispatch/M10/toolfix-b9/report-r3.md) · [验收证据摘要](F:/codist/run/toolfix-b9-r3/sha256.txt)