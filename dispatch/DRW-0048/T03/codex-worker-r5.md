DRW-0048/T03 run5：rev12 的三条 P1 已修，七套指定测试 **127/127** 通过，图纸检查通过，清单与九条声明路径一致。

- 显式重派复用档四守卫：仅重新激活不会解除 `BLOCK_NO_ROUTE`。回归确认零探测、零进程、零新增事件。
- 无版本任务阻塞按 `@1` 校验；loop-only 码和非任务封套携带第九码均返回 `E_FIELD_OUT_OF_RANGE`，零新增事件。合法任务封套仍可写入并回放。

已写入 `dispatch/DRW-0048/T03/draft.md:1`（`STATUS: draft`），证据见 `run/r5-*.out`。未写 `report.md`，未暂存或提交。