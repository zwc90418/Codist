STATUS: done

- **P1**：W-05 经 `Ledger.append`，W-09 经 `Ledger.rotate`；高水位轮转由下一次 append 触发。W-07 独立结构读；W-08/W-11 只读验链及 HEAD，无写边。
- **P2-1**：W-01/02 由新路径守卫先拒绝；W-04 重算 hash 后才测非法 payload；W-11 把 `E_HEAD_MISMATCH` 归给 `Ledger.verify`；W-14 非法 SQL 不进 render，合法 SELECT 单独取证。
- **P2-2**：测试由实际 unittest 步骤消费；T08 `plan#main` 只消费 events/fold/query/render，移除图内已有消费者的豁免，不把锁或 append 算作 plan 依赖。
- **完整性**：`8/57/36/13/26 → 8/58/36/13/26`；原 57 步未删、命令和预期退出码未变。26 个原始 case 逐条匹配；新增 `C-08-20` 合法 SQL CLI smoke。
- **门禁**：`list` 2→0；`full` 1 次，退出 0。工具注册 rev2（`drawing.validated` seq 6），保留 rev1。`drawing_hash=c118e67759fe7f074c967d742e8ea7880cb2b3994c10fd613d8374ad0e552675`。
- **未证明**：4 条 covers、6 条仅顺序声明告警；实现测试、独立干跑与 astra 复审未执行。placeholder 保留 M8 债务，不是开工许可；已停止，等待督导复审。
