r3 的 P1 已修复：公开写入口会在落盘前拒绝缺省或回退的 `ledger_seq`，真实 pair 检查也返回 0。本轮仍有一个 P2：仓内回归测试没有直接锁住这条公开入口。

**P0**
- 无。

**P1**
- 无。`src/codist/impact_cone.py:166` 先执行 `verify_record(..., require_head=True)` 等校验，有问题即抛错；只有全部通过才进入写盘层。CLI（`src/codist/impact_cone.py:288`）、T0 脚本（`dispatch/M7B/scripts/write_impact36b.py:36`）和 `arch_impact` 的 `@2` 分支（`src/codist/arch_impact.py:203`）共用该入口。
- 只读探针直接调用 `write_record`，仅替换原子写函数：真实 `r2@306` 的内存副本升为 `r3` 后，缺省序号报 `E_IMPACT_SHAPE`，回退到 `304` 报 `E_IMPACT_CONE_MISMATCH`，两次写调用均为 **0**；保留 `306` 的正对照触及写探针 **1** 次，未实际落盘。另实跑 `impact_cone check --pair PRD-0001.rev36__ARCH-0001.rev27`，退出码 **0**，`--json` 输出 `[]`。

**P2**
- **生产入口缺少直接拒写断言，且 unchecked 不只用于坏记录。** `tests/test_impact_cone.py:945` 和 `tests/test_impact_cone.py:1253` 断言的是校验器结果，不是 `write_record` 拒绝且不写盘；`tests/test_impact_cone.py:417` 的正常基线也走 unchecked。若从公开入口删掉校验，这些断言仍可能通过。**最小修法：**让正常写入用例走 `write_record`；对缺省序号和 `r2@306 → r3@304` 直接调用该入口，分别断言异常码及 `write_json_atomic.assert_not_called()`。仅在故意构造坏记录或历史快照时保留 unchecked。

**P3**
- **行数收据已过时，但硬门限全部通过。** `dispatch/M7B/T3-FIX3/report.md:16` 记为 `285/198/345`，当前实测为 **292/198/345**，仍满足 `300/200/350`；`dispatch/M7B/T3-FIX3/report.md:19` 记为净减 203，当前为 `1768 → 1567`，净减 **201**，与 Git 的 `115 − 316` 一致。**最小修法：**追加本轮实测值，不改代码凑旧数字。
- **r3 的写集归属收据仍未闭环。** `dispatch/M7B/T3-FIX3/review/codex-r3.md:15` 提出的旧 T0 记录处置问题，不能由 `dispatch/M7B/T3-FIX3/report.md:22` 的未修改声明或真实 pair 检查通过来证明。**最小修法：**由督导补开始、结束时的路径与哈希，由 T0 确认旧记录处置；不据此认定 T3 越权。

P0=0 P1=0 P2=1 P3=2  
CONCLUSION: fail