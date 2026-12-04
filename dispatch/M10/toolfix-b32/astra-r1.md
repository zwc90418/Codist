FAIL

一次消费记录缺失后，同一授权可以被另一个 dispatch/run 重新领用。另有两处门禁绑定缺口。三项均影响 B32 的放行条件。

### P1 findings

| 编号 | 位置 | 静态复现路径与影响 | 最小修法 |
|---|---|---|---|
| F-01 `BIZ_AC_MISMATCH` | [supervisor_bundle.py:273](F:/codist/src/codist/supervisor_bundle.py:273) · [supervisor_bundle.py:282](F:/codist/src/codist/supervisor_bundle.py:282) | 派发 A 已消费授权。若宿主恢复后保留 `ca`、丢失 `cu`，派发 B 的新请求没有自己的 `adm`，因此得到 `replay=False`，可以重新创建归属 B 的 `cu`。现有测试分别覆盖了完整 `cu` 下的跨派发冲突，以及缺失 `cu` 后 **A 自身**的冷重放，漏掉了两者的组合。 | 首次消费时原子地将授权转成已绑定 dispatch/run 的持久状态。消费凭据缺失或与该状态不一致时拒绝。补上“A 已完成、消费凭据缺失、B 首次申请”的用例，断言评审调用为零。 |
| F-02 `BIZ_AC_MISMATCH` | [supervisor_bundle.py:179](F:/codist/src/codist/supervisor_bundle.py:179) · [supervisor_bundle.py:284](F:/codist/src/codist/supervisor_bundle.py:284) | 授权后、首次准入前，若 `.codist/agents.json` 字节变化，`workspace_fp` 不变，因为扫描排除了 `.codist`。首次请求没有旧 `material_key`，第 289 行比较的宿主与快照均已取到新配置。只要门禁退出事实相同，旧授权仍可消费。第 881 行的测试只覆盖了**准入之后**的门禁漂移。 | 签署 `ca` 时一并绑定现有 `gate_inputs_digest` 所代表的门禁输入，首次消费前核对。增加“签名后、首次准入前配置变化，但门禁仍返回 0”的拒绝用例。 |
| F-03 `BIZ_AC_MISMATCH` | [supervisor_bundle.py:217](F:/codist/src/codist/supervisor_bundle.py:217) · [supervisor_bundle.py:290](F:/codist/src/codist/supervisor_bundle.py:290) · [supervisor_bundle_state.py:134](F:/codist/src/codist/supervisor_bundle_state.py:134) | 门禁子进程的工作目录是只读快照，但继承了宿主的 `PYTHONPATH`。本次环境中该值是 `F:\codist\src`。对直接以 `{python} -m codist.…` 启动的门禁，`src` 布局下可从快照外导入实现。此时退出码即使与包内事实相符，也不能证明运行的是已签名材料。新增正例只检查了快照内文件的写权限。 | 在 `_run_gate_isolated` 为子进程显式设置快照内的模块搜索路径。增加模块型门禁，断言实际导入模块的 `__file__` 位于快照，并覆盖宿主预设绝对 `PYTHONPATH` 的情况。 |

### P2 / P3 findings

**P3 · 可读性。** `_cold_recover_host` 将受管身份检查、请求排序、磁盘检查和带副作用的重放调用压进一个返回表达式。对照 HEAD，原先可以分别核查请求筛选与重放顺序。最小修法是恢复局部变量和显式循环，从冷热路径重复的请求处理逻辑中节省行数。未发现独立的 P0 或 P2 项。[supervisor_bundle.py:337](F:/codist/src/codist/supervisor_bundle.py:337)

### 其余核查结论

- **普通零改动与授权字段。** 正常请求无 `ca` 时仍以原错误码、`/changed` 和原文拒绝。采纳路径核对宿主签名、task、bundle SHA、权威 declared、活动 drawing pin，以及授权、当前扫描结果、dispatch 基线三方指纹。指纹覆盖扫描范围内的路径、字节、大小和文件系统执行位／Git mode。门禁配置的例外见 F-02。[supervisor_bundle.py:116](F:/codist/src/codist/supervisor_bundle.py:116) · [supervisor_bundle.py:268](F:/codist/src/codist/supervisor_bundle.py:268)
- **严格验包与逐字节重放。** 采纳会重读 canonical manifest、diff 和全部材料。发布使用原 `at`、原 `code_facts`，并比较重建字节与固定目录回读字节。我独立调用只读 `verify_bundle`，确认当前 T02 的五个文件和 `task.diff` 均匹配，1492 字节 manifest 的 SHA-256 为 `0e664055a3d9263dff9e9c2ae902f44b0349798701ed25114c0c15e09ca46152`。[code_bundle.py:148](F:/codist/src/codist/code_bundle.py:148) · [supervisor_bundle.py:236](F:/codist/src/codist/supervisor_bundle.py:236) · [supervisor_bundle.py:293](F:/codist/src/codist/supervisor_bundle.py:293)
- **首绑、轮次与收据。** 静态调用链保留请求首绑、material key、`adm → rd → rdc`、未知结果拒绝重调，以及真实桥回执和报告摘要核对。完整记录下，同派发冷重放会重建并验报告，第二个派发会因 `cu` 归属冲突被拒。新增端到端用例读取桥回执及 worker `receipt.json`，并断言评审精确调用一次。[supervisor_bundle.py:303](F:/codist/src/codist/supervisor_bundle.py:303) · [supervisor_bundle.py:318](F:/codist/src/codist/supervisor_bundle.py:318) · [supervisor_bundle.py:338](F:/codist/src/codist/supervisor_bundle.py:338) · [test_supervisor_bundle.py:854](F:/codist/tests/test_supervisor_bundle.py:854)
- **文件范围。** 实测 `supervisor_bundle.py` 恰好 400 行，测试文件相对 HEAD 新增 192 行、删除 0 行。state 文件与图纸无差异。工作树另有账本、运行记录及 T02 源码改动，其中 T02 五个文件能由冻结包核对。仅凭这棵共享工作树无法把其余改动归因给 B32。受审实现中未见新增模块或直接构造 worker 收据的路径。

本次未运行测试套件、未写 Git。文件系统只读，指定的 `dispatch/M10/toolfix-b32/astra-r1.md` 核查时为 0 字节，本报告未能落盘。