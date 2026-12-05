# DRW-0024/T04 rev1 — R13 只读复审

按图纸 T04 和 `ruling-1.md` 至 `ruling-9.md` 复审工作树，以后续裁定为准。请静态核销 `review-r12.json` 的四项 P1，重点检查最高轮不回退、原语缺失的启动拒绝、原子且不可覆盖的正式 JSON 提交、提交后不可回滚、自检失败不报成功，以及对应离线测试是否真实触达接缝。查找本轮引入的 P0/P1，仍成立的 P2 逐项列出。只读，不运行测试，不改 Git/账本或工作树。

只输出 JSON 对象，不加围栏：{"conclusion":"pass|fail","findings":[{"severity":"P0|P1|P2","path":"...","line":1,"problem":"...","fix":"..."}]}。
