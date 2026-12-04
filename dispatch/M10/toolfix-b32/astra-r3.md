FAIL

**P1 · F-06：直接签发的 `ca-*` 可以没有对应的 baseline 持久标记。** 正式预授权路径已经补上标记，但公开的 `authorize_cumulative_bundle` 仍接受未标记的已注册 baseline。当 `_staged` 和 baseline 标记都为 `None` 时，签发函数跳过摘要检查，仍写入 `ca-*`。如果该授权随后丢失，producer 会按普通派工处理真实 delta，可能覆盖原累计 bundle 和 diff。第 2 项未通过。[签发条件](F:/codist/src/codist/supervisor_bundle.py:171) · [普通 delta 分支](F:/codist/src/codist/supervisor_bundle.py:258) · [发布写入](F:/codist/src/codist/supervisor_bundle.py:230)

**静态复现依据。** 现有用例已经证明，默认 `marked=False` 的 producer 注册后可以直接签发。删除授权的回归用例则显式传入 `marked=True`。沿前一用例的初始化路径，在首次 admission 前发生后一用例覆盖的“授权丢失且出现真实 delta”条件，热 producer 和从同一 `bl-*` 恢复的 producer 都缺少触发拒绝的标记。本次未执行该反例。[默认值](F:/codist/tests/test_supervisor_bundle.py:1010) · [直接签发成功](F:/codist/tests/test_supervisor_bundle.py:1046) · [删除授权用例](F:/codist/tests/test_supervisor_bundle.py:1265)

**最小修法。** 在签发入口统一要求已验签的 baseline 标记等于待授权摘要，缺失或不符即在创建 `ca-*` 前拒绝。将直接签发的正例改用带标记的 baseline，并增加“未标记 baseline 不能签发”的断言。这样普通派工仍可发布真实 delta，所有成功签发的累计派工都具备丢失授权后的保护。[签发入口](F:/codist/src/codist/supervisor_bundle.py:167)

### 十项裁决

| 项 | 裁决 |
|---|---|
| 1 · F-04 | **原发现关闭。** `ca-*` 仅按 `(task, dispatch_id, run_id)` 定位。授权在场时，同一 producer 的新增、修改、删除及受支持的 mode 漂移均在普通发布前被拒绝。删除或覆盖 manifest 不会改变授权键。累计分支只核对重建及回读字节，宿主不会覆盖原包或 diff。[授权查找](F:/codist/src/codist/supervisor_bundle.py:257) · [同 producer 断言](F:/codist/tests/test_supervisor_bundle.py:1208) |
| 2 · baseline 标记 | **未通过。** 正式 `cs-*` 路径把摘要写入签名 `bl-*`，热 producer 和 `recover` 都保留它。直接签发仍可生成无标记授权，见 F-06。[持久化](F:/codist/src/codist/supervisor_bundle.py:389) · [恢复](F:/codist/src/codist/supervisor_bundle.py:253) |
| 3 · F-05 | **原发现关闭。** `cs-*` 在仓外按 task 和已验证账本头签名，同体幂等。`wrap_execute` 先验票，随后正式入口写 `requested`、`started`。宿主持锁复核活跃派工和 `requested.prev_hash`，签发 `ca-*`、删除票据后才调用 `execute`。票据未进入 prompt。独立转发夹具仅核对身份、转发原字节并恢复报告 ACL；仓外部署脚本未纳入本次核验。[正式入口](F:/codist/src/codist/supervisor_wake.py:384) · [持锁消费](F:/codist/src/codist/supervisor_bundle.py:391) · [转发夹具](F:/codist/tests/test_supervisor_bundle.py:916) |
| 4 · Windows 锁 | **风险 6.3 关闭。** `host_key()` 的磁盘读取与 Windows 零共享打开受同一 `_STATE_LOCK` 保护，持锁缓存、长度检查及已知指纹回滚拒绝均保留。既有 Windows 子进程原始输出记录了 `winerr=32`、读密钥失败及外部签发失败。[临界区](F:/codist/src/codist/supervisor_bundle_state.py:247) · [零共享打开](F:/codist/src/codist/supervisor_bundle_state.py:267) · [原始输出](F:/codist/dispatch/M10/toolfix-b32/run/40-r2-unittest-bundle.out:4) |
| 5 · 轮次与发布记录 | **风险 6.1、6.2 关闭。** 累计采纳拒绝 round 2、3；用例核对两轮都没有 `adm-*`、`rd-*` 或评审调用。预授权对应的 `pub-*` 已加入整轮 `protected_files`，独立子进程在 worker 执行期写打开得到 `PermissionError`。[轮次守卫](F:/codist/src/codist/supervisor_bundle.py:261) · [钉锁](F:/codist/src/codist/supervisor_bundle.py:386) · [轮次断言](F:/codist/tests/test_supervisor_bundle.py:989) |
| 6 · 零改动与重放 | **通过。** 普通零改动保留原 `/changed` 拒绝。跨 task、dispatch、run 或复制 `ca-*` 不能通过载荷身份核对；将旧 `cs-*` 复制到新 head 键也被拒绝。[跨身份断言](F:/codist/tests/test_supervisor_bundle.py:1029) · [跨 head 断言](F:/codist/tests/test_supervisor_bundle.py:1327) |
| 7 · 首绑与收据 | **通过。** 原始请求字节首绑、material key、`adm/rd/rdc` 一致性及未知结果禁重跑均保留。正式桥接夹具核对磁盘桥回执、报告摘要和 worker 生成的 `receipt.json`，同派工冷重放后评审累计一次。[首绑](F:/codist/src/codist/supervisor_bundle.py:274) · [桥回执核对](F:/codist/src/codist/supervisor_bundle.py:337) · [冷重放及收据断言](F:/codist/tests/test_supervisor_bundle.py:969) |
| 8 · 快照与门禁 | **累计采纳分支通过。** 门禁子进程清除继承的 Python 搜索路径，从只读快照导入。baseline、工作树、declared、drawing pin、gate inputs、bundle/diff 漂移及预置假绿均有对应拒绝；实跑事实在 admission 前比较。[导入路径](F:/codist/src/codist/supervisor_bundle.py:206) · [事实核对](F:/codist/src/codist/supervisor_bundle.py:280) · [双布局用例](F:/codist/tests/test_supervisor_bundle.py:793) |
| 9 · 写集与冻结材料 | **行数及冻结材料通过，写入归属只能部分核实。** 独立计数为 **400 / 398 行**。只读 `verify_bundle` 核实 T02 五文件、1,492 字节 manifest 和 110,451 字节 diff 均匹配施工前记录。受审 B32 实现未见新增模块，既有 state schema 版本常量未改，新增 `cs-*` schema 与可选 baseline 字段符合裁定。共享树另有 T02 和账本等差异，无法仅凭当前 Git 状态证明本轮作者只写过四个允许文件及证据目录。[冻结记录](F:/codist/dispatch/M10/toolfix-b32/run/38-r2-t02-before.out:1) · [设计写集](F:/codist/dispatch/M10/toolfix-b32/design.md:14) |
| 10 · P3 与总裁决 | **原 P3 关闭。** `_cold_recover_host` 已显式筛选请求、按数字轮次排序并逐项重放。未发现独立 P0、P2 或剩余 P3。新 P1 F-06 阻断本轮通过。[恢复循环](F:/codist/src/codist/supervisor_bundle.py:325) |

本次复审未运行测试套件、未写 Git。已核对既有原始输出，bundle 18 项、state 7 项均为 `OK`。当前文件系统仅授予读取权限，指定的 `dispatch/M10/toolfix-b32/astra-r3.md` 核查时为 **0 字节**，以上报告未落盘。[bundle 输出](F:/codist/dispatch/M10/toolfix-b32/run/40-r2-unittest-bundle.out:41) · [state 输出](F:/codist/dispatch/M10/toolfix-b32/run/41-r2-unittest-bundle-state.out:36)