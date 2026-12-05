P2-1、P3-1 已修复，验收报告 [report-r4.md](F:/codist/dispatch/C8-B/report-r4.md:1) 标记为 `STATUS: done`。

- 两个读盘入口已迁入 `drawing_readers`。`drawing_audit` 的指定 `git grep` 无匹配，行数从 386 降至 255，新模块为 139 行，棘轮文件无增长。
- `drawing` 恢复了 5 个兼容符号，测试以 `is` 确认重导出保持对象同一性。
- 指定的 293 项测试全部通过。`arch check` 仅新增 5 条与 `drawing_readers` 未注册归层相关的预期错误，由督导在 rev21 处理。`W_ARCH_LAYER_IMPORT_STALE` 仍为 0。