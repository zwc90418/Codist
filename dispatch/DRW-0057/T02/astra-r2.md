VERDICT: fail  
COUNTS: P0=0 P1=2 P2=1 P3=0  
FINDINGS:
- [P1] `src/codist/closure.py:939`、`src/codist/closure.py:944` | **P1-2 未关闭**：普通 L1 判定拒绝隔离违规，但收口的 `align` 判定仍可把它当作合格反例。 | `_ac_passed` 的 `command` 和 `cases` 分支都不查 `isolation_violation`。声明 `expect_exit=42` 且不声明 `expect_code`，或同时声明 `E_TEST_ISOLATION`，都可匹配违规回执；`src/codist/closure.py:1033` 因此不报对齐缺口。`tests/test_m10_runtime.py:155` 的三组反例覆盖了 `case_results`，没有覆盖这条判定路径。
- [P1] `drawings/DRW-0057.md:314`、`src/codist/test_isolation.py:99` | **新增阻塞：C-07 经真实收口入口运行时无法得到图纸要求的退出码 0。** | 外层门重新包装内层探针时，在 `src/codist/test_isolation.py:106` 传入外层标记。`tests/test_m10_runtime.py:142` 故意触发的拒绝会在 `src/codist/test_isolation.py:54` 写这个标记；即使测试正确断言内层退出 42，外层仍在 `src/codist/test_isolation.py:137` 以 42 退出。直接跑套件的 61 项通过不覆盖这层嵌套。
- [P2] `src/codist/test_isolation.py:34`、`src/codist/test_isolation.py:42` | **入口装了门，但会改变被验命令的语义。** | 解析器只保留 `-O`，丢弃 `-W`、`-X` 的声明值；例如 `python -W error -m unittest …` 会被执行为没有 `-W error` 的测试，原应因警告失败的证据可能变绿。不支持的选项应明确拒绝，而不是静默改跑另一条命令。

COVERAGE: 已逐条静态核过六条及兜底；未运行测试、未修改文件或账本。  
① **P1-1 按“是否装门”关闭**：`src/codist/test_isolation.py:20` 按模块入口而非固定位置识别；`tests/test_m10_runtime.py:132` 覆盖 `python -B -m unittest` 及 `-O/-X/-B` 不同排列，`tests/test_m10_runtime.py:151` 还核对真实收口执行器的违规退出码。选项保真问题另列。  
② **P1-2 未关闭**：专码 42 和普通 case 拒绝已落实（`src/codist/test_isolation.py:18`、`src/codist/closure_model.py:400`），但 `align` 漏判，见第一条。  
③ **P2-1 关闭**：`tests/test_m10_runtime.py:116` 让子进程吞异常、父测试用 `check=False`；`tests/test_m10_runtime.py:144` 同时验证 unittest 自报 `OK` 而门退出 42。共享标记确实生效；它对嵌套自检的影响见第二条。  
④ **P2-2 关闭**：两张活动图、M9、M17 均精确比较 `gaps`（`tests/test_m10_runtime.py:193`、`tests/test_m10_runtime.py:210`、`tests/test_m10_runtime.py:232`、`tests/test_supervisor_queue.py:423`）；把缺口对象固定成 M17 过不了活动图和 M9。  
⑤ **P2-3 关闭**：`tests/test_m10_runtime.py:252` 记录进程内 TLS 状态；`tests/test_m10_runtime.py:284` 至诊断后比较完整环境、TLS 状态及仓外凭据访问，前后均仅对同一路径做存在性检查；可信宿主绕行和凭据字节不变断言均保留（`tests/test_m10_runtime.py:295`、`tests/test_m10_runtime.py:299`）。  
⑥ **P2-4 关闭**：`tests/test_supervisor_wake.py:527` 的差异只有离线夹具及两处调用，符合 `dispatch/DRW-0057/T02/prompt-r3.md:22` 的授权。未发现可归因于 r3 的未申报改动或五个保护目录越权写入；这些目录在轮前已脏（`dispatch/DRW-0057/T02/console-r3.log:209`、`dispatch/DRW-0057/T02/console-r3.log:221`），共享工作树不能证明绝对零写入。  
兜底：未见 r3 新增 `skip`、`expectedFailure`、放宽或删除既有断言，也未见生产逻辑移入测试。此前替换历史夹具时删除的 `seq == 310` 不是 r3 改动，M7B→M8 行为断言仍在 `tests/test_next_stage.py:244`。