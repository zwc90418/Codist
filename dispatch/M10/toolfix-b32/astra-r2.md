FAIL

F-01、F-02、F-03 按 r1 各自的复现条件均可关闭。r2 仍有两项 P1：授权后的工作树漂移可能覆盖累计包，Windows 正式派工也缺少可靠的签发时机。

### P1 findings

**F-04 · 已授权派工发生新增或字节修改时，可能覆盖原累计包。** 静态复现路径是保留签发 `ca-*` 时的活动 producer，在首次请求前新增一个普通文件，或修改一个已有文件的内容。`_snapshot` 发现非空 delta 后立即返回，跳过授权指纹核对。若门禁仍绿，后续会按普通派工写入 `adm-*`，并以本轮 delta 重写 `task.diff` 和 `code-bundle.json`。原累计包中的其余文件由此退出本轮评审。现有漂移测试在改文件后创建了新 producer，重新捕获 baseline，恰好避开了生产分支。最小修法是在非空 delta 分流前识别本派工已签的累计授权，指纹失配即拒绝。回归用例应沿用原 producer，断言 admission 缺失、评审调用为零、原包和 diff 字节不变。[提前返回](F:/codist/src/codist/supervisor_bundle.py:267) · [普通发布写入](F:/codist/src/codist/supervisor_bundle.py:241) · [测试重新捕获基线](F:/codist/tests/test_supervisor_bundle.py:1062)

**F-05 · Windows 正式派工启动后，外部 orchestrator 无法可靠签发 `ca-*`。** 静态复现时序是正式督导写入 `dispatch.started`，执行线程进入 `wrap_execute`，随后外部转发进程按设计调用授权 API。此时督导在整个 worker 执行期间以零共享模式持有 `host.key`。外部进程没有督导进程内的密钥缓存，在验证 persisted baseline 时就需要重新打开该文件，签发会失败。端到端用例把签发放在同进程的模拟 adapter 回调里，因此能命中缓存。最小修法是把操作员显式指定的累计包摘要交给持锁宿主，在已确认 `started`、执行 worker 之前完成签发，并用独立转发进程验证正式时序。[设计规定的顺序](F:/codist/dispatch/M10/toolfix-b32/design.md:67) · [正式启动入口](F:/codist/src/codist/supervisor_wake.py:390) · [整轮持锁](F:/codist/src/codist/supervisor_bundle.py:397) · [Windows 锁模式](F:/codist/src/codist/supervisor_bundle_state.py:156) · [同进程测试回调](F:/codist/tests/test_supervisor_bundle.py:861)

### P0 / P2 / P3 findings

未发现独立 P0 或 P2。**P3 保留。** `_cold_recover_host` 把请求筛选、轮次排序和有副作用的重放调用写在同一个返回表达式里。核查多个请求的恢复顺序时，需要同时追踪三步。最小修法是保留数字轮次排序，将重放展开为显式循环。此项本身可按 pass-with-notes 处理。[supervisor_bundle.py:337](F:/codist/src/codist/supervisor_bundle.py:337)

### 十项裁决

| 项 | 裁决 |
|---|---|
| 1 · F-01 | **关闭。** `ca-*` 键和签名载荷都绑定 `(task, bundle_sha256, dispatch_id, run_id)`。A 的授权保留、删除、复制到 B 键，以及只换 dispatch 或 run，都不能授权 B。完整记录下，同派工冷重放核对原报告摘要，评审累计一次。[签发](F:/codist/src/codist/supervisor_bundle.py:178) · [载荷核对](F:/codist/src/codist/supervisor_bundle.py:270) · [跨身份断言](F:/codist/tests/test_supervisor_bundle.py:971) · [冷重放断言](F:/codist/tests/test_supervisor_bundle.py:907) |
| 2 · F-02 | **关闭。** 签发从已验签、已核对身份的 `bl-*` 恢复 gates。累计采纳在首次写 `adm-*` 前比较签名摘要，覆盖 gates、配置文件字节和相关账本事件的序号、类型及哈希。配置与 gates 各有首次准入反例，均断言门禁仍绿且拒绝后无 admission。账本项由摘要实现及既有账本漂移用例佐证。[基线读取](F:/codist/src/codist/supervisor_bundle_state.py:324) · [摘要组成](F:/codist/src/codist/supervisor_bundle_state.py:205) · [准入前比对](F:/codist/src/codist/supervisor_bundle.py:277) · [首次准入反例](F:/codist/tests/test_supervisor_bundle.py:1082) |
| 3 · F-03 | **关闭。** 子进程移除继承的 `PYTHONPATH`、`PYTHONHOME`、`PYTHONUSERBASE`，再将 `PYTHONPATH` 设到快照内。测试在宿主绝对路径放置同名模块，对 `src/` 和根目录两种布局分别执行 `-m`，断言实际 `__file__` 精确等于快照内文件。[子进程环境](F:/codist/src/codist/supervisor_bundle.py:216) · [双布局断言](F:/codist/tests/test_supervisor_bundle.py:792) |
| 4 · 普通零改动 | **通过。** 缺少本派工签名授权时，保留原 `/changed` 错误，评审调用为零。[拒绝分支](F:/codist/src/codist/supervisor_bundle.py:269) · [调用次数断言](F:/codist/tests/test_supervisor_bundle.py:949) |
| 5 · 授权后漂移 | **不通过。** 删除及受支持的 mode 变化会在提取阶段拒绝。零 delta 采纳分支会核对 baseline 指纹、declared、drawing pin、bundle、diff 和门禁输入。新增及已有文件的字节修改可触发 F-04。[删除与 mode 检查](F:/codist/src/codist/supervisor_bundle.py:152) · [采纳比对](F:/codist/src/codist/supervisor_bundle.py:272) |
| 6 · 严格验包与假绿 | **累计采纳分支通过。** `verify_bundle` 重读材料并重建 canonical manifest。宿主在只读快照实跑门禁，再比较事实；预置绿、实跑红的用例断言无 admission、无评审调用。[严格验包](F:/codist/src/codist/code_bundle.py:148) · [实跑与比对](F:/codist/src/codist/supervisor_bundle.py:289) · [假绿断言](F:/codist/tests/test_supervisor_bundle.py:1077) |
| 7 · 原包字节 | **累计采纳分支通过。** 重建使用原 `at` 和 `code_facts`，并比较重建字节和固定目录回读字节。本次独立调用只读 `verify_bundle`，确认当前 T02 的五个文件及 diff 均匹配，manifest 为 1,492 字节，SHA-256 为 `0e664055a3d9263dff9e9c2ae902f44b0349798701ed25114c0c15e09ca46152`。F-04 的普通发布分支会覆盖该包。[原事实复用](F:/codist/src/codist/supervisor_bundle.py:294) · [字节比对](F:/codist/src/codist/supervisor_bundle.py:236) |
| 8 · 首绑与收据 | **原有约束保留。** 请求原始字节首绑、material key、`adm → rd → rdc`、未知结果禁重跑、磁盘桥回执及报告摘要核对均仍在。正例读取真实 worker `receipt.json` 并检查制品哈希。正式接入仍受 F-05 阻塞。[首绑与未知结果](F:/codist/src/codist/supervisor_bundle.py:301) · [桥回执核对](F:/codist/src/codist/supervisor_bundle.py:341) · [worker 收据断言](F:/codist/tests/test_supervisor_bundle.py:898) |
| 9 · 范围与行数 | **行数及原测试保留通过。** 独立计数为 400 行。相对 HEAD，测试文件新增 338 行、删除 0 行，state 文件无差异。共享树另有改动，T02 的五个源码及测试文件已由冻结包核实归属；无法仅凭工作树证明全部改动的作者。受审 B32 实现未见新增模块。[实现末行](F:/codist/src/codist/supervisor_bundle.py:400) · [T02 冻结清单](F:/codist/dispatch/DRW-0059/T02/code-bundle.json:1) |
| 10 · 可读性与总裁决 | **FAIL。** P3 可单独保留。阻断本轮的是 F-04 和 F-05。 |

本次未运行测试套件、未写 Git。已有回据显示 bundle 套件首次因 Windows 密钥锁竞争失败，重试 15 项通过，state 套件 6 项通过。当前文件系统仅授予读取权限，指定的 `dispatch/M10/toolfix-b32/astra-r2.md` 核查时为 0 字节，本报告未落盘。[首次失败记录](F:/codist/dispatch/M10/toolfix-b32/run/20-r1-unittest-bundle-attempt1.out:49) · [重试记录](F:/codist/dispatch/M10/toolfix-b32/run/20-r1-unittest-bundle.out:32) · [state 记录](F:/codist/dispatch/M10/toolfix-b32/run/21-r1-unittest-bundle-state.out:33)