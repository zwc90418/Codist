FAIL

**P1 · F-06 仍可在签名累计基线尚存时回退到普通发布。** 定位在 [supervisor_bundle.py:259](F:/codist/src/codist/supervisor_bundle.py:259)。`load_persisted_baseline` 遇到 `mreg-*` 缺失会立即返回 `None`，不会读取同身份仍在磁盘上的 `bl-*`。因此，`doc is None` 同时涵盖了正常未注册派工和注册记录丢失的累计派工。[supervisor_bundle_state.py:324](F:/codist/src/codist/supervisor_bundle_state.py:324)

**静态复核路径。** 沿用缺授权回归里的同身份未标记热实例 `other`、真实 delta 和首次 admission 前的状态。若 `mreg-*` 也已丢失，原签名 `bl-*` 即使仍含正确累计摘要，第 259 行也会放行。既有 state 测试已经覆盖了注册成功后丢失 `mreg-*` 的情形，但只检查冷恢复返回 `None`。热实例直接处理请求时，后续一致性检查允许夹具中尚未绑定请求的 `pub-*` 继续。门禁通过后，普通发布会覆盖原 `task.diff` 和 `code-bundle.json`，使原累计改动退出本轮评审。该组合由当前代码静态推导，本轮未执行。[缺授权夹具:1389](F:/codist/tests/test_supervisor_bundle.py:1389) · [注册记录丢失夹具:570](F:/codist/tests/test_supervisor_bundle_state.py:570) · [发布前一致性检查:352](F:/codist/src/codist/supervisor_bundle_state.py:352) · [普通发布写入:230](F:/codist/src/codist/supervisor_bundle.py:230)

**最小修法。** 在缺授权、内存无标记且加载结果为 `None` 的普通回退入口，区分真正没有基线与同身份仍留有带累计标记的签名 `bl-*`。后者以 `E_REVIEW_RECORD_STALE /host-state` 在扫描前拒绝。保留冷恢复对 `mreg-*` 的提交要求，并给 `other` 增加这一组回归，复用已有的零调用和原字节断言。[回退入口:259](F:/codist/src/codist/supervisor_bundle.py:259) · [共用断言:1029](F:/codist/tests/test_supervisor_bundle.py:1029)

P0、P2、P3 无新增 finding。八项裁决如下。

| 项 | 裁决 |
|---|---|
| 1. 缺授权平面 | **部分通过。** 内存标记非空即拒绝。可加载的签名基线按键存在性判断，值为 `null` 也拒绝。真正未注册的普通实例仍可继续。遗漏的是上述 `mreg-*` 丢失、带标记 `bl-*` 尚存的状态。[守卫:259](F:/codist/src/codist/supervisor_bundle.py:259) |
| 2. 有授权平面 | **通过。** 判序保持 `/root` → `/round` → `/identity` → 双标记比较。内存与持久化标记均须等于授权摘要。基线无标记、异值或缺失均报 `STALE /host-state`，异身份由读取层以同码同路径拒绝，均早于扫描。[采纳守卫:261](F:/codist/src/codist/supervisor_bundle.py:261) · [身份校验:325](F:/codist/src/codist/supervisor_bundle_state.py:325) |
| 3. 27 格闭合 | **表内成立，实际状态未闭合。** 按调查对 `P` 的定义，只有 #01 普通派工和 #14 合法累计派工可完成，全部材料同指 `D′` 等价于 #14。问题在于 #01 的 `P0b` 把所有缺 `mreg-*` 的情况都记为 `P无`，因而掩盖了上述仍有签名累计证据的路径。[调查定义:21](F:/codist/dispatch/M10/investigation-b32-f06-matrix.md:21) |
| 4. 错误与副作用 | **两条守卫实际命中时通过。** 首次请求报既有 `/host-state` 错误，早于扫描、快照物化、门禁、`adm-*`、发布、round claim 和评审。既有 `rb-*` 请求首绑发生在守卫之前。七例均核对了原累计包和 diff 字节。P1 路径未命中守卫，原字节保护不成立。另，调查 #27 中仅磁盘制品摘要失配时，既有 `/artifact` 校验发生在扫描之后。[首绑与快照:274](F:/codist/src/codist/supervisor_bundle.py:274) · [扫描与验包:264](F:/codist/src/codist/supervisor_bundle.py:264) |
| 5. 普通派工 | **通过。** 已注册普通派工零改动仍报 `E_FIELD_OUT_OF_RANGE /changed`。加入真实 delta 后，测试核对发布字节、admission、claim、完成记录及恰好一次评审。无持久化基线的普通 producer 仍走原提取路径。[普通派工:1073](F:/codist/tests/test_supervisor_bundle.py:1073) · [未注册实例:382](F:/codist/tests/test_supervisor_bundle.py:382) |
| 6. 既有安全面 | **F-04、F-05 与风险 6.1、6.2、6.3 维持关闭；F-06 未关闭。** 签发入口、正式 `cs-* → wrap_execute → ca-*` 顺序、round 2/3 限制、请求首绑、未知结果禁重跑及快照门禁均未被这两行削弱。保留的 Windows 探针记录 `winerr=32`，冷重放后的评审调用总数断言为 1。[持锁签发:391](F:/codist/src/codist/supervisor_bundle.py:391) · [冷重放:982](F:/codist/tests/test_supervisor_bundle.py:982) · [未知结果与首绑:1185](F:/codist/tests/test_supervisor_bundle.py:1185) · [Windows 原始输出:7](F:/codist/dispatch/M10/toolfix-b32/run/64-r4-supervisor-bundle.out:7) |
| 7. 测试诚实性 | **七例属实，尚缺一组。** 红例为缺授权时的同值、异值、`null` 三例，以及有授权时基线无标记、异值、删除、异身份四例。共用断言逐例检查扫描 0 次、无 admission、无 round claim、评审 0 次及两份原始字节。已核对原始输出，修复后 bundle 22 项、state 7 项通过。缺口是未标记热实例与注册记录丢失的组合。[七个红例:50](F:/codist/dispatch/M10/toolfix-b32/run/57-r4-red.out:50) · [共用断言:1029](F:/codist/tests/test_supervisor_bundle.py:1029) · [bundle 结果:45](F:/codist/dispatch/M10/toolfix-b32/run/64-r4-supervisor-bundle.out:45) · [state 结果:34](F:/codist/dispatch/M10/toolfix-b32/run/65-r4-supervisor-state.out:34) |
| 8. 写集与行数 | **通过。** 在内存中仅还原第 259、263 行后，生产文件整份 SHA-256 与施工前记录一致，共 **400 行**。独立重算确认 state 两文件、T02 五文件、1,492 字节累计 bundle 和 110,451 字节 diff 均与冻结摘要一致。图纸、账本目录摘要匹配，未见本轮新增生产模块或更改 schema。[施工前摘要:1755](F:/codist/dispatch/M10/toolfix-b32/console-r4.log:1755) · [T02 冻结清单:1](F:/codist/dispatch/M10/toolfix-b32/run/62-r4-t02-before.out:1) |

本轮只读审查，未运行测试套件，未写 Git。工作区仅授予读取权限，指定的 [astra-r5.md](F:/codist/dispatch/M10/toolfix-b32/astra-r5.md) 核查时为 0 字节，本报告未落盘。