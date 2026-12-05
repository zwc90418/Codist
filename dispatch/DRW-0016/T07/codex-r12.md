P0=0 P1=0 P2=0

**r11 的 P2：已核销。** [review.py:712](/F:/codist/src/codist/review.py:712) 捕获存在性查询的 `OSError` 并返回 `True`，不会将查询失败误判为“没有账本”。`request`、`tick`、`argue` 的后续写入故障均有异常收口；`PermissionError` 对应 `E_INTERNAL:`、exit 3，并保留 `--json` 输出。[test_m6_review.py:400](/F:/codist/tests/test_m6_review.py:400) 已加入所述两组回归断言。

六问复核未发现新问题：

| 核对项 | 结论 |
|---|---|
| 四个 case | 均有实际断言，含坏占位、文件快照及真实 parser 检查 |
| 能力表／越权拒绝 | 事件角色复用账本权威；审计失败不掩盖原 `E_CAPABILITY` |
| run/tick、root/artifact | 符合 §4.1；artifact 字节读取不依赖 root |
| 惰性接口 | 缺失、调用签名不符、返回结构错误均走 exit 2 并点名接口 |
| 评审只读 | 独占创建、硬链接不覆盖；未发现删除或覆盖既有文件的调用 |
| 基线 | 复算确认原 366 条及顺序不变，追加 24 条；总数与 ratchet 均为 390，摘要匹配冻结常量 |

payload 与既有账本形状一致；夹具边界未发现问题；未引入 `codist.ledger` 模块依赖。

本轮仅静态审查与只读摘要复算，未修改文件，未运行测试套件。