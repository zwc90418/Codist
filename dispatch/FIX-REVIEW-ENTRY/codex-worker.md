已完成。冷启动和沙箱轮次改由督导在沙箱外运行 `scripts/review_sandbox.py:46` 发起只读评审；worker 不再自评审，等报告落盘后再注册或收口。派工模板已更新（`docs/DISPATCH-TEMPLATE.md:31`）。

四条验证命令退出码均为 `0`，4 项单测全部通过。`--dry-run` 只输出完整 argv，未启动评审或生成评审文件。

已写 `dispatch/FIX-REVIEW-ENTRY/report.md:1` 和 `dispatch/FIX-REVIEW-ENTRY/receipt.md:1`。未跑冷启动、未改图纸或账本、未操作 Git。停在这里，等待独立 Astra 复审。