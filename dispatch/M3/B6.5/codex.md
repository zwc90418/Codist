P0=0 / P1=0 / P2=0

1. **真实 producer 冻结：静态核对通过，接缝实测未完成。** [record_dispatch](/F:/codist/tests/test_task_freeze.py:240) 确实调用 `parse_spec/request/end`；测试覆盖 expected、traces 拒绝及未派工任务放行。ended 按 dispatch_id 回查，独立配对断言通过，不会被 requested 冻结结果掩盖，也不把 dispatch_id 当任务号。

2. **旧口径兼容：通过。** 内存实测确认 activated/completed/accepted 和历史 dispatch 的 `payload.task_id` 仍冻结；[drawing_id 过滤](/F:/codist/src/codist/drawing.py:1129) 保留且验证通过。

3. **红绿证据：未达到验收条件。** 使用现有 Python 3.12.9、禁写字节码运行：
   - 红证：`testsRun=6 failures=2 errors=4`。
   - 冻结测试：26 条，11 通过、15 errors。
   - 其余指定测试：62 条，1 通过、61 errors。
   
   临时目录不可写导致环境错误，不能据此判定实现缺陷，也不能宣称全绿。

阻断：当前沙箱为全文件系统只读，测试无法创建临时目录。下一步需在允许写临时目录的环境重跑三个指定命令，确认红证严格为 `6/6/0`、冻结测试 26 条全过。