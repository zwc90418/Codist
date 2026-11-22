r3 指出的 `impact_cone.write_record` 序号漏洞已修复，但另一个公开 `@2` 写入口仍能写入回退记录，因此本轮不通过。以下写入探针均在内存中拦截落盘；未改文件、未改 Git、未跑全量套件。

**已核实**
- `src/codist/impact_cone.py:166` 先以 `require_head=True` 校验，再调用落盘函数；`src/codist/impact_cone_inputs.py:96` 同时检查前序 `@2` 下界和当前账本头。用真实 `r2@306` 构造 `r3`：缺省序号返回 `E_IMPACT_SHAPE`，序号 `304`、`305` 均返回 `E_IMPACT_CONE_MISMATCH`，三次原子写调用均为 **0**。
- `src/codist/impact_cone.py:288` 的 CLI 和 `dispatch/M7B/scripts/write_impact36b.py:36` 的 T0 脚本确实调用同一公开入口。真实 `impact_cone check --pair PRD-0001.rev36__ARCH-0001.rev27` 本轮实跑退出码为 **0**。

**P0**
- 无。

**P1**
- `src/codist/arch_impact.py:198`：公开的 `write_impact_v2` 转入本模块的 `write_record`，而不是已修复的入口。对同一份 `r3@304`，探针观察到临时写入和 `os.replace` 各调用 **1** 次，没有拒绝。**最小修法：**在 `arch_impact.write_record` 的 `@2` 分支委托给 `impact_cone.write_record`，让两个公开入口都受同一门禁约束；保留 `@1` 既有逻辑。

**P2**
- `src/codist/impact_cone.py:166`：CLI 和脚本共用落盘入口，却不共用完整校验。将真实记录的 `evidence.diff_sha256` 改为 64 个零后，CLI 使用的公共校验返回 `E_IMPACT_EVIDENCE`，直接调用 `write_record` 却触达原子写 **1** 次。**最小修法：**抽出 `src/codist/impact_cone.py:282` 的完整写前校验，供 CLI 和公开写入口共用。
- `tests/test_impact_cone.py:417`：正常记录也走 `_write_record_unchecked`，并非只用它造坏记录。`tests/test_impact_cone.py:1253` 断言的是校验器返回值，没有断言公开写入口抛错且不落盘。**最小修法：**正常夹具走 `write_record`；仅给故意损坏或模拟历史落盘的夹具保留 unchecked。对缺省、非账本头、低于前序三种输入直接调用公开入口，断言异常及原子写调用为零。

**P3**
- `dispatch/M7B/T3-FIX3/report.md:16`：收据的 **285/198/345** 已过时；当前树用两种方法复核均为 **292/198/345**，仍满足 **300/200/350**。`arch_impact.py` 从 HEAD 的 **1768** 行降到 **1565** 行，净增 **−203**，与 Git 的 `113 − 316` 一致。**最小修法：**只更新行数收据，无需再压代码。
- `dispatch/M7B/T3-FIX3/report.md:21`：r3 的写集归属问题仍只有执行方声明，没有轮前、轮后路径与哈希差分；共享工作树的删除和未跟踪状态不能证明由 T3 所为。**最小修法：**由督导补独立差分收据，T0 单独确认旧记录处置。

P0=0 P1=1 P2=2 P3=2  
CONCLUSION: fail