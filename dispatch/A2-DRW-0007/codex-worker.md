**STATUS: blocked。** DRW-0007 保持 `codist/drawing@5` rev3，未迁移、签字或注册。

- **REQ-77 / AC-96①③**：结构重复判定未接入 PRD 注册门，且缺少「同源锚点、同验收命令」分支；近似重复虽进入待处置清单，注册门却不检查是否已有「合并／保留」结论。
- **REQ-76 / AC-95④⑦**：原子豁免节改正文后仍被放行；现有工具能重建条款骨架，但未找到按约定阈值复算优先回填清单的实现。

rev3 的 list 检查和 **45 项定向测试**均通过；这不代表 rev4 或上述缺口通过验收。12 个分句已写入 [audit.md](F:/codist/dispatch/A2-DRW-0007/audit.md:1)，实测与哈希见 [report.md](F:/codist/dispatch/A2-DRW-0007/report.md:1)。已在 [blocked.md](F:/codist/dispatch/A2-DRW-0007/blocked.md:3) 提交 `propose(repair)`：请督导另派生产修复，完成后再继续 rev4 迁移。