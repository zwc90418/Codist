# DRW-0054 rev1 候选评审（只读）

只读 `dispatch/DRW-0054/`、`dispatch/M10/investigation-dispatch-r1.md`、`drawings/DRW-0049.md`、`src/codist/drawing.py` 和 `prd/PRD-0001.md` 的相关合同。不要改文件、不要运行测试或校验、不要执行 Git 写操作。

以 `dispatch/DRW-0054/draft/DRAW-0054.md` 为评审对象，判断 T01–T05 是否落实调查的最小修法、清单生产者与消费边、初次暂停/合法裁决/单次恢复、定向重派的权限和前置，以及 pin/BOM 是否只改诊断。检查 wiring 的正例/负例是否触达实际边，是否放宽判据，是否超出四个不可改模块及各行数额度。对既有 PRD 命令核对逐字引用；新增测试是未来交付，不应声称已运行。

list 已实测存在外部前置 findings：`E_TRACE_OUT_OF_SCOPE`（REQ-149/159/174/178 归 M7/M8/M9）、`E_ARCH_MODULE_UNKNOWN`（六个新模块尚未登记到 rev56）、`E_OWNER_DUPLICATE`（`supervisor_budget` 未授权移交）、`E_PLACEHOLDER_MISSING`（`reviews/` 不在写权范围）。区分这些客观未解前置与可在候选内部修复的问题；不要建议绕过门禁。

逐条写 P0/P1/P2（含对象、理由、最小改法），末尾给 P0/P1 计数和结论。没有证据不要猜。
