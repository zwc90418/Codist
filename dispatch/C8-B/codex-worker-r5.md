C8-B r5 已完成，P1-1 和 P2-3 均已修复。验收报告见 [report-r5.md](F:/codist/dispatch/C8-B/report-r5.md:1)，首行为 `STATUS: done`。

- P1-1：`drawing_audit` 用显式导入按需加载检查器，保留缺项诊断。`drawing_inputs` 的动态导入扫描无匹配，service 依赖为 0。
- P2-3：按 `after` 闭包逐对验证引用。计划中其他里程碑并行时，已能证明先后的引用照常通过。目标与本图并行、计划不可读时仍报 `E_ENTRY_REF_NO_DEPENDENCY`，文案分别说明原因。
- 指定的 314 项测试及补跑的 144 项测试全绿。`arch check` 退出 `0`，0 错误，6 条既有警告。`drawing_inputs`、`drawing.py`、`drawing_audit` 分别为 334、1473、280 行，均低于各自上限。