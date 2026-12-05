VERDICT: fail  
COUNTS: P0=0 P1=1 P2=0 P3=0  
FINDINGS:
- [P1] `src/codist/test_isolation.py:102`、`src/codist/test_isolation.py:108`、`src/codist/test_isolation.py:137` | 显式内层命令的拒绝即使未被断言，也不会让外层失败。 | 是否使用独立标记只取决于启动参数。内层因拒绝退出 42 后，外层只检查子进程是否仍在运行及自己的标记，不区分「已核对 42」和「忽略 42」。因此后一种情况下，被验命令仍可报成功。`tests/test_m10_runtime.py:116` 的忽略退出码用例只覆盖共享标记的普通子进程。

COVERAGE: 三条返工与三项兜底均已逐项静态核对；未运行测试，未修改文件或账本。
- ① **align：关闭。** `src/codist/closure.py:938`、`src/codist/closure.py:945` 的 `command`、`cases` 与 `src/codist/closure_model.py:400` 的 `case_results` 共用 `src/codist/closure_model.py:341` 的合格判据。`tests/test_m10_runtime.py:187` 覆盖两种分支；`tests/test_m10_runtime.py:198` 经 `check_align_retires` 断言：即使 42 和 `E_TEST_ISOLATION` 都匹配，违规回执仍产生 `E_ALIGNMENT_REQUIRED`，非违规对照则无缺口。
- ② **嵌套自检：未关闭。** 正确断言拒绝后不污染外层，有 `tests/test_m10_runtime.py:144` 的内层断言和 `tests/test_m10_runtime.py:176` 的外层 `0 / isolation_violation=False` 断言。自报 `OK` 仍被判 42，有 `tests/test_m10_runtime.py:144`、`tests/test_m10_runtime.py:147` 证明，但仅限普通子进程；显式内层命令仍有上述 P1。
- ③ **选项保真：关闭。** `src/codist/test_isolation.py:41` 保留 `-W` 的值，`src/codist/test_isolation.py:48` 透传；不支持的选项在 `src/codist/test_isolation.py:24` 明确返回 42 和 `E_TEST_ISOLATION`。`tests/test_m10_runtime.py:208` 断言无选项退出 0、`-W error` 与 `-Werror` 均退出 1 且不属隔离违规；`tests/test_m10_runtime.py:213` 核对不支持选项的退出码、错误码和选项内容。
- ④ **断言与职责：** 未见 r4 放宽或删除既有断言、新增 `skip` / `expectedFailure`，或将生产判定移入测试。
- ⑤ **行数：** 对照 `dispatch/DRW-0057/T02/prompt-r4.md:29`，两种计数一致：`closure.py` 1469（0）、`closure_model.py` 899（−3）、`test_isolation.py` 143（0）、`doctor.py` 1380（0）、`supervisor_wake.py` 400（0）、`supervisor_close_packet.py` 60（0）。逐文件均净 ≤0。
- ⑥ **写集：** 按 `drawings/DRW-0057.md:455`、`dispatch/DRW-0057/T02/prompt-r4.md:28` 及该文件第 36 行授权的回执核对，未发现可归属于 r4 的越界写入；未把共享工作树相对 HEAD 的既有差异计作本轮改动。