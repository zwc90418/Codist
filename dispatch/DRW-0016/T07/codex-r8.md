P0=0 P1=1 P2=0

1. **[P1] 清理仍存在检查与删除之间的竞态；r7 P1：未核销。**

   **证据：**[review.py:151](/F:/codist/src/codist/review.py:151) 检查 inode，随后检查 reparse，最后在第 154 行按路径 `unlink()`。这几步不是原子操作；`_bind_directory()` 仅保存身份快照，没有持有阻止目录替换的句柄。

   可达顺序：inode 与 reparse 检查通过 → 将父目录换成指向制品目录的 junction → `unlink()` 删除该目录内同名既有文件。无需让受害文件具有相同 inode，因为身份检查发生在替换之前。

   调用路径仍包括：
   
   - `run` 的目录变化、正常发布、异常分支：[review.py:860](/F:/codist/src/codist/review.py:860)、[review.py:866](/F:/codist/src/codist/review.py:866)、[review.py:876](/F:/codist/src/codist/review.py:876)。
   - `argue` 发布后的 pending 清理：[review.py:1283](/F:/codist/src/codist/review.py:1283)；目录复查在清理之后。

   **影响：**仍可能删除既有制品或账本目录内的同名文件，违反 REQ-127；事后返回 2/3 无法恢复误删内容。

   **最小修法：**取消这些未经原子保护的按路径清理，保留恢复材料并保持重试兼容；如需自动清理，须将校验与删除绑定到实际文件句柄，并保护父目录链，不能继续靠增加 `stat` 复查解决。补充“最后一次身份检查通过后、`unlink` 前替换目录”的受控回归；当前 [test_m6_review.py:185](/F:/codist/tests/test_m6_review.py:185) 和第 217 行仅覆盖发布时替换、首次绑定前 junction。

r7 子项核销：报告发布覆盖路径 **已核销**；pending 覆盖路径 **已核销**（`O_CREAT|O_EXCL` 不截断既有文件，不同内容拒绝）；清理误删路径 **未核销**。`os.replace` 确实只剩文档描述。

| 六问 | 复核结论 |
|---|---|
| 四个 case 真判 | 均有实际断言；c3 未覆盖上述清理窗口 |
| 能力表／越权拒绝 | 集中于 `review_schema.CAPABILITIES`，账本角色取既有表 |
| run/tick §4.1 | 参数符合合同；artifact 从当前工作目录读取，不随 root 改变 |
| 惰性接口 | 缺失、调用签名不符、返回结构错误均有退出 2 并点名路径 |
| 评审只读 | 未满足，见 P1 |
| 基线 | 复算确认原 366 条及顺序不变，追加 24 条，总数与 ratchet 均为 390；摘要与冻结常量一致 |

退出码、首行、`--json`、既有账本 payload 形状及夹具边界未发现新增问题；未引入 `codist.ledger` 依赖，使用的是 `ledger_core`／`ledger_store`。

本轮仅静态阅读与基线数据复算，未修改文件、未运行测试套件。