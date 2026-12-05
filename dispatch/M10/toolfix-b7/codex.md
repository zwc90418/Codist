B7 的授权记录路径已修通。`codist.grant record` 在沙箱写入 `repair_amend@1` 事件 `seq=1690`，现有授权判据返回 `True`。**真实账本零写入**，未提交，未执行 amend。

C-1、C-2、C-4、C-5、C-6 通过。`ledger_shapes.py` 从 605 行减至 604 行，`grant.py` 保持 255 行。C-3 两次复跑均有 50 个失败，未修改的 `HEAD` 副本也复现了这 50 个失败。验收按派工要求记为阻塞。[blocked.md](/F:/codist/dispatch/M10/toolfix-b7/blocked.md)

**DRW-0056 rev6 仍不能执行 amend。** 即使补齐正式授权，当前已用 4 次、有效预算 3 次，预算检查仍会报 `E_SCOPE_FROZEN`。[只读核对](/F:/codist/run/toolfix-b7/07-rev6-preconditions.out)