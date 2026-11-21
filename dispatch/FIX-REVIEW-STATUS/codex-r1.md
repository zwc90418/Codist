**评审通过。未发现残余 P0、P1 或 P2。**

1. **状态与计数**：`src/codist/teaching.py:269` 仍要求 `registered` 记录包含 `review`。`completed` 和 `attempted` 要求 `rounds >= 1`，`not_run` 要求 `rounds == 0`。三种状态都要求四个计数存在且为非负整数，不接受布尔值；`p0/p1` 必须为 0。`attempted` 没有绕过计数校验，但其零值也不证明没有缺陷。
2. **旧记录兼容**：只有省略 `status` 才按 `completed` 校验；显式 `null` 不算缺省。真实 `docs/teaching/M7.json:16` 绑定的 RUN10 记录无 `status`、`p2=2`，M7 只读检查通过；旧测试夹具无 `status`、`p2=4`，原样通过。
3. **五条断言齐全**：`tests/test_worker_contract.py:3831` 覆盖缺省通过、`attempted/2` 通过、`not_run/0` 通过、`completed/0` 拒绝、未知状态拒绝。`p2=0` 只写进新增子用例的副本；原夹具先以 `p2=4` 验证，随后恢复原始字节，未掩盖旧断言。`run/01`、`run/02` 分别记录 8 项和 178 项，均为 `OK (skipped=1)`；跳过的是同一符号链接子用例，不是状态断言。
4. **文档一致**：`docs/WORKER.md:140` 与 `docs/DISPATCH-TEMPLATE.md:29` 都区分“尝试过但没有有效报告”和“未运行”，并明确两者都不等于零缺陷。
5. **M7 未重签**：`run/04` 顶层 `ok:true` 表示当前检查通过，`gaps:[]` 表示本次未发现收口缺口；`event_digest_matches:false` 表示当前证据摘要与历史收口事件摘要不同。`run/03` 指向已有事件 `seq 296`。这是 `check`，不是 `confirm`，不能作为重新签署或改写历史的收据。

**P3（非阻塞）**：可补一条 `attempted/2, p1=1` 必须拒绝的回归断言，直接锁住“尝试未完成也不能放宽 P1”的行为。现实现已拒绝该输入。

本次独立评审仅核对差异和已有回执；没有跑测试套件，没有改文件，也没有写账本。

建议督导提交本次变更。