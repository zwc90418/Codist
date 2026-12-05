# DRW-0043/T02 施工要点（预览/非常规派工 3 条 P2）

## 本班职责

修 3 条 P2，全在 `src/codist/supervisor_preview.py` 的读取与提交后复核路径上：
`D-71858d1e` F-01/F-02、`D-7cd482aa` F-01。原始发现文本在下面只读引用的评审记录里，逐条读。

## 具体要做的事

1. **D-71858d1e F-02 有界读取**：图纸正文与归档现在直接 `read_bytes()`，既不检查打开对象是不是普通文件，
   也没有读取上限；预览与常规首派都可能在哈希校验前阻塞或读入任意大小的文件。改成与同模块读取 REGISTRY
   相同的受限读取：先确认打开的描述符是普通文件，再只读上限加一字节。**首次读取与提交后复核两条路径都要走它**。
2. **D-71858d1e F-01 复核失败收据**：指导已经替换成功、随后图纸复核读失败时，现在只返回普通错误
   （`E_INTERNAL`），调用方拿不到收据，但下一轮能读到本次新指导。改成让调用方能区分「未写入」与「已写入、
   复核失败」：返回带该信息的收据或分类错误，不盲目回滚已完成的替换（并发修改不许被覆盖）。
3. **D-7cd482aa F-01 按 at 截断**：非常规派工的收口检查现在把完整账本传给收口判定，未来时间戳的
   `drawing.closed` 会阻塞当前时刻本应合法的派工。改成只传 `at` 时刻之前的事件（与同一调用里
   `drawing.activated` 的口径一致）。
4. **先红后绿**：为 1–3 各写能复现现状的用例（超限文件与链接/非常规文件在哈希校验前被拒；替换成功后复核
   失败可区分；未来 `drawing.closed` 不阻塞），先跑出失败并落红证（首次改实现之前采集，mtime 早于实现文件），
   再改实现转绿；最后跑完全部回归跑道。
5. **评审**：按 worker 提示里的 `review run` 命令跑本轮评审（本轮 dispatch id、self-review-round 1），
   `codist.review check` 要 `records=ok`；P0、P1、P2 全清后才写 `report.md`。

## 硬约束

- `supervisor_preview.py` 现在 392 行：先腾再增，不许为腾行删判据。
- 只改本任务声明的文件；`supervisor_wake.py`（保护路径）与 T01 的三个模块一行不动。
- 不放宽非常规派工的写入黑名单与三轴校验；预览不得改动图纸正文；常规首派不得阻塞等督导复核。
- 回归跑道文件（`test_dry_run_timestamp_gate.py`、`test_worker_contract.py`）一行不改。
- 红证必须原样保留；不执行任何 Git 写操作；不改账本、图纸与队列。
- 同一份发现最多两轮；仍过不去就停下并在报告里写清卡在哪条判据，不要自行豁免或改判。

## 只读引用

- src/codist/supervisor_preview.py
- tests/test_supervisor_preview.py
- tests/test_dry_run_timestamp_gate.py
- tests/test_worker_contract.py
- reviews/D-71858d1ee4ef416bb24fac6c0fc6749a.json
- reviews/D-7cd482aa47624f4c8ed5b259737e3c1e.json
- src/codist/worker_prompt.py
