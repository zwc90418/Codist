# 独立只读评审：DRW-0003 / T07

你是独立评审者，只读。仓库根：`F:\codist`。不要改文件、不要跑写命令（e2e 一次约 13 分钟，别跑）。

对象：收口 e2e 与总收据（`drawings/DRW-0003.md` T07）。
交付：`tests/test_contract_closure_e2e.py`、`dispatch/DRW-0003/receipt.md`。

## 判据

1. e2e 是否真的在**临时副本**上跑四阶段：删 manual 记录 → confirm 2、事件数不变；恢复 →
   confirm 0、恰好一条 `milestone.closed`；check 0；再 confirm 幂等 0、事件数不变。
2. 副本账本是否截到 seq 74 并用 `recover` 重建；真仓库账本是否逐字节未变；临时目录是否清理。
3. 为什么在 `unittest discover` 下 skip、只在显式模块路径跑；这个跳过是否会让全量测试
   永久失去 e2e 覆盖，有没有别的执行入口（C-03）。
4. 两处“副本内自洽修正”（plan --write、给 test_closed_milestones 的 RealRepositoryTest 加 skip）
   是否只改副本、是否伪造证据。
5. 收据是否如实记录：C-03 809s、真账本 81→81、全量 920/1 skip、五条残留风险。
6. 有没有改 `src/codist/**`、drawings/prd/ledger/docs/其他测试；有没有新 P0/P1。

输出 P0/P1/P2 + `文件:行` + 最后一句 **能收** 或 **不能收**。
