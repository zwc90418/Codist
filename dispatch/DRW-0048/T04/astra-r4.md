P0: 0
P1: 1
P2: 0
P3: 0

## 六问裁定
1. ref：**已修。** `src/codist/doctor.py:102` 沿符号 ref 链读取内容，只接受完整的 40/64 位十六进制 OID，并用 `seen` 拒绝环。已有松散 ref 即使为空、非十六进制、长度错误或含额外正文，也不会回退到同名 packed ref 判绿。`tests/test_m10_preflight.py:170` 和 `tests/test_m10_preflight.py:187` 覆盖四个指定场景；正例确实构造了 commit 对象。门禁本身核验到 OID，不核验对象库完整性。
2. runner-env：**已修。** `src/codist/channel_adapter.py:237` 在进入 live probe 前拒绝不支持 `env` 的 runner，原因是 `runner_env_unsupported`；未传 `env` 时，调用仍省略该关键字。`tests/test_m10_preflight.py:516` 同时断言拒绝路径未建探针目录、未建 spool、未调用 runner 或 spawn，以及普通旧调用成功。
3. env 快照：**已修。** `src/codist/channel_adapter.py:258` 在执行上下文和文件 I/O 前复制为私有 `dict`，校验副本；`src/codist/channel_adapter.py:296` 只传副本。`tests/test_m10_preflight.py:541` 在校验后把原映射改成含 NUL 的值，断言 `Popen` 收到的是 runner 所见的同一副本，子进程读到的仍是原先校验过的值。
4. 治理范围：**不是“什么都能过”，但仍有漏判。** `tests/test_m10_preflight.py:324` 将 401 行 src 与 500 行 tests 同放写集：src 以 `remaining=-1` 报红，tests 如实报告 500 行、不参与判定；只把 src 降到 400 行才绿。该用例证明正常枚举时门禁有效，未覆盖漏枚举的 src。
5. 夹具：**未削弱。** `git diff -- tests/test_channel_adapter.py` 只有两个测试方法里的三处假 runner 签名增加 `env=None`：`tests/test_channel_adapter.py:597`、`tests/test_channel_adapter.py:621`、`tests/test_channel_adapter.py:658`。没有删用例、加 `skip`、反转成功预期或放宽错误码断言。
6. 新假绿：**有一处。** `write-set-margin` 把“没有枚举到”当作“不受治理”，即使随后按写集路径实际读到了超限源码，也可以判绿。其余三项未发现同类回退。候选的七个绑定均已核对 SHA-256 和字节数；本轮未跑测试、未改文件、未写 Git。

## Findings
- [P1] `src/codist/doctor.py:250` — 治理资格由先前的目录枚举结果决定，而非由声明路径决定。若目录允许按已知文件名读取、但不允许列目录，或文件在枚举后、读取前出现，`src/codist/thing.py` 即使实测 401 行，也会走“不受治理”分支，跳过 400 行上限；若无其他越线项，该门禁即绿。建议按已校验的仓内相对路径判定治理范围，另行处理文件是否存在、能否读取。补一例：枚举漏掉 `thing.py`，实际可读 401 行，仍须报告 `remaining=-1` 并拒绝。

## 结论
fail