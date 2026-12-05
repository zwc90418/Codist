VERDICT: pass
COUNTS: P0=0 P1=0 P2=0 P3=0
FINDINGS:
-（无）
COVERAGE: 三项行为及兜底均已只读核对；未运行测试、未修改文件、未写账本。
① **未声明的拒绝必失败。** 每次启动都登记子进程；收尾时，无论子进程仍在运行，还是已经退出 `42`，只要未查收，外层就退出 `42`。见 `src/codist/test_isolation.py:112`、`src/codist/test_isolation.py:136`。显式内层命令被忽略的用例见 `tests/test_m10_runtime.py:126`。
② **核对的是同一次启动。** 仅精确匹配 `argv` 的启动进入声明；必须恰好匹配一个 `Popen` 对象，并从该对象读到退出码 `42`，才移除它。见 `src/codist/test_isolation.py:113`、`src/codist/test_isolation.py:27`。相同 `argv` 再启动不继承查收，见 `tests/test_m10_runtime.py:142`；C-07 已有执行记录为 `actual_exit=0`、`isolation_violation=False`，见 `dispatch/DRW-0057/T02/console-r5.log:3047`。
③ **退出 `0` 不能覆盖拒绝标记。** 拒绝时先写标记；收尾独立检查残留标记，命中仍退出 `42`。见 `src/codist/test_isolation.py:68`、`src/codist/test_isolation.py:136`。用例分别核对子进程确实退出 `0`、父测试报告 `OK`、外层仍失败，见 `tests/test_m10_runtime.py:132`、`tests/test_m10_runtime.py:178`。
兜底：未见既有断言删除或放宽，未新增 `skip` / `expectedFailure`。`src/codist/test_isolation.py:143` 为末行；按 `dispatch/DRW-0057/T02/prompt-r5.md:26` 的既有生产文件口径，其余五个文件均净增 `0`。测试文件因新增反例而增长，不在该行数限制内。对照 `drawings/DRW-0057.md:455`、`dispatch/DRW-0057/T02/prompt-r5.md:32`，未发现可归属于本轮的越界改动。