真实 `impact_cone check --pair PRD-0001.rev36__ARCH-0001.rev27` 退出码为 **0**。公共写入口现在会在落盘前拒绝缺省序号和低于前序 `@2` 的序号，但仍允许用旧账本头写新修订。本轮只读，未改文件、未改 Git、未跑全量套件。

**P0**
- 无。

**P1**
- **脚本写入口未强制绑定当前账本头。** `src/codist/impact_cone.py:166` 调用 `verify_record` 时未传 `require_head=True`；CLI 在 `src/codist/impact_cone.py:282` 另做严格校验，脚本 `dispatch/M7B/scripts/write_impact36b.py:39` 则直接调用公共入口。以真实 `r2@306` 为前序、用内存探针替代原子写：缺省序号和 `r3@304` 均被拒，写调用均为 **0**；仅在内存中将账本头推进到 `307` 后，`r3@306` 在严格校验下被拒，公共入口却调用原子写 **1** 次。**最小修法：**公共入口显式传 `require_head=True`；历史 `check` 保留回放语义。
- **T0 脚本在校验前删除旧记录。** `dispatch/M7B/scripts/write_impact36.py:39` 和 `dispatch/M7B/scripts/write_impact36b.py:38` 均先 `unlink()`，再调用 `write_record`。旧文件存在时，即使新记录被拒，旧文件也已删除；这是脚本路径的风险，不是认定本轮实际执行过删除。**最小修法：**移除预删除，交由公共入口处理获准的原地升级或另写新修订；旧记录退役单独确认。

**P2**
- **缺少公共写入口的拒绝回归断言，且 unchecked 不只用于坏记录。** `tests/test_impact_cone.py:1253` 和 `tests/test_impact_cone.py:1275` 测的是 `verify_record`，未直接断言 `write_record` 拒绝且零写入；`tests/test_impact_cone.py:417` 连正常基线记录也走 unchecked。**最小修法：**正常新写夹具走公共入口；只给故意损坏或模拟已落盘历史的夹具保留 unchecked。对缺省、低于前序、等于前序但落后于当前头三例，直接断言公共入口抛错且原子写未被调用。

**P3**
- **行数收据过期，硬上限仍通过。** `dispatch/M7B/T3-FIX3/report.md:16` 写的是 `285/198/345`；按文件字节分行和 `rg` 独立复算，当前为 **292/198/345**，均在 `300/200/350` 内。`arch_impact.py` 从 HEAD 的 `1768` 行降至 `1565` 行，与差统计 `113−316=−203` 一致。**最小修法：**更新首项行数为 `292`。
- **r3 的写集归属收据仍未闭合。** `dispatch/M7B/T3-FIX3/review/codex-r3.md:15` 要求独立收据，`dispatch/M7B/T3-FIX3/report.md:21` 仍是写集自述，不能据此认定 T3 越界或排除越界。**最小修法：**由督导附轮前、轮后路径与哈希差分，T0 单独确认旧记录处置。

P0=0 P1=2 P2=1 P3=2  
CONCLUSION: fail