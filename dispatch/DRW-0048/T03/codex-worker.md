**DRW-0048/T03 阻塞，未交付。** `worker run --dispatch-target` 匹配清单后不经过 `supervisor_judge`。离线复现确认：里程碑已收口、只有历史激活且无现行授权记录时，仍启动了 fake 通道。修复需要在 `worker.py` 接入裁决，超出 T03 写集。

已将复现、退出码和解阻步骤写入 `dispatch/DRW-0048/T03/blocked.md:1`。图纸门禁通过；C-01～C-06 因测试模块未创建而未通过。未修改四个交付路径，未创建 `draft.md` 或 `report.md`。

下一步请督导授权 `worker.py` 属主接线：在探测通道前，按图、任务、版本核验现行 current 写权，并执行裁决。