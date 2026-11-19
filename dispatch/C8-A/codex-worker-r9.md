已完成。`drawing_codes.py` 从 812 行降到 **808 行**，达到审批上限。`terminal_rows()` 的完整投影和 `KNOWN_REJECT_CODES` 的组成经改前改后比对一致，`arch/ratchet.json` 未改动。

`arch check` 中原有的 `E_ARCH_RATCHET_GROWTH` 已消失，同一位置现在输出：

```text
W_ARCH_RATCHET_APPROVED /ratchet/src/codist/drawing_codes.py: src/codist/drawing_codes.py 从 768 增到 808，审批上限 808。复核审批依据与行数上限
```

检查仍退出 `2`。改前已存在的 5 条阻断均保留，包括 4 条 `clock` 临时红和 `E_ARCH_PRD_NOT_LATEST`（ARCH pin 为 rev33，已登记到 rev34）。

四组定向测试共 **64 项全绿**，含文档投影测试。回执见 [report-r9.md](F:/codist/dispatch/C8-A/report-r9.md:1)，首行为 `STATUS: done`。