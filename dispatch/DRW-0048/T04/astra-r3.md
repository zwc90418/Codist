P0: 1  
P1: 3  
P2: 0  
P3: 0

## 七问裁定
1. git：**指定的结构用例已修，仍有假绿。** 只有 `.git/HEAD` 会红；有 `objects/`、合法 HEAD 和对应 ref 文件的最小结构会绿；40/64 位十六进制 detached HEAD 也会绿。`tests/test_m10_preflight.py:76` 确实创建了分支 ref 和 `objects/`，不是又只造 HEAD；但对象目录为空，夹具只证明结构，不证明 HEAD 能解析到真实提交。更直接的漏检是：即使分支 ref 文件为空，也会绿。
2. pin：**已修。** `src/codist/doctor.py:183` 按图取可见注册中的最高 revision，再按该注册核正本 revision/hash，并比较活动 pin。`tests/test_m10_preflight.py:345` 覆盖了两个不同的红灯：正本仍是 rev1，以及正本已换 rev2 但 pin 仍是 rev1；两者都点名 rev2。补齐 rev2 激活后三者一致才绿。
3. 收口三态：**已修。** 无注册图 → 不适用；有未关闭候选但缺 pin → 红；仅有已关闭历史注册 → 不适用。`src/codist/doctor.py:189` 在调用候选回退逻辑前区分了这三态，不再要求重激活历史图。
4. 探针 env：**默认执行路径已修，“始终”未成立。** 父 TEMP 本就在仓外时，默认 runner 的 `Popen` 仍收到本轮 `codist-probe-*` 目录，见 `tests/test_m10_preflight.py:451`。但不接受 `env` 的注入式 runner 会走兼容分支，显式环境在那里被丢弃。
5. env 校验：**题列静态非法输入已修，校验结果未固定。** 非映射、非字符串键值、空键及含 NUL 的键值均在 `_execution_context`、spool 和 `fake` 分支之前返回 `rejected/E_FIELD_OUT_OF_RANGE`。但传给 runner 的仍是调用者原映射，不是已校验的快照。
6. repr：**已修。** `src/codist/channel_adapter.py:59` 设置了 `repr=False`；非法环境的拒绝只返回固定错误码。`tests/test_m10_preflight.py:480` 同时检查请求和拒绝结果的 `repr()` 不含哨兵。
7. 新风险：**没有把“有图缺 pin”放宽为绿，也没有新增两种模式的 pin 判据分叉。** 两种模式共用 `src/codist/doctor.py:330`；既有差异是评审角色选择，以及无当前任务时仅 supervisor 预看下一任务写集。真正的收口阻塞在测试文件：**只升 ARCH rev53 不能解除它的 486/400 红灯。**

## Findings
- [P0] `src/codist/doctor.py:111` — 松散 ref 只检查 `is_file()` 就返回成功，不读内容。因而合法的符号 HEAD 加空分支文件和 `objects/`，仍被报告为有效工作树。建议保持零 spawn，至少把松散 ref 解析到合法 OID，拒绝空值、坏值及循环引用；用可解析到真实提交的正例与空 ref 反例区分“文件存在”和“引用有效”。
- [P1] `src/codist/channel_adapter.py:212` — 旧签名 runner 的包装器接收 `env` 后调用 `runner(argv, **kwargs)`，静默丢掉它。如果该 runner 启动子进程，探针就继承父环境，却仍可能报告成功。建议 live probe 要求 runner 支持 `env`，不支持则在启动前明确拒绝；普通未传 `env` 的旧调用可保持兼容。
- [P1] `src/codist/channel_adapter.py:264` — 校验遍历 `request.env`，到 `src/codist/channel_adapter.py:301` 仍把同一可变映射交给 runner。调用者在两者之间修改值，便可让未经校验的环境抵达 spawn；若改成含 NUL 的值，失败会迟至 spool 写入以后。建议在任何 I/O 前复制成私有字典，校验并只传递该副本。
- [P1] `src/codist/doctor.py:249` — 写集逐路径套用行限，但基线生成器 `src/codist/ratchet_inputs.py:17` 只枚举 `src/codist/*.py`，固定基线校验器 `src/codist/arch_ratchet.py:122` 也不接受 `tests/`。所以按现有规则，只要该测试仍在写集且超过 400 行，就会反复拒绝；这不是 rev52 数值过期，也不能靠 rev53 冻结解决。就本轮而言，可在保留断言的前提下把该文件收至 ≤400 行；若测试也应允许冻结，则须同步修改基线生成与校验规则。

六个 bundle 绑定的 SHA-256 和字节数均匹配。本轮仅静态复核，未跑测试、未改文件、未写 Git。

## 结论
fail