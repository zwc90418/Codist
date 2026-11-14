P0=0 P1=0 P2=1

**r10 P2：已核销。** [review.py:501](/F:/codist/src/codist/review.py:501) 已将存在性检查、identity 构造及审计写入纳入 `except Exception`；失败后继续输出原 `E_CAPABILITY`、exit 2 和 JSON。[test_m6_review.py:383](/F:/codist/tests/test_m6_review.py:383) 的两组异常注入断言符合要求。取 event 仍在 `try` 外，但当前只是能力表查询，不构成上述异常缺口。

**[P2] 正常落账路径的存在性检查仍可抛裸异常。**

- **位置：**[review.py:1396](/F:/codist/src/codist/review.py:1396)。
- **证据：**授权后的 `request` 进入 `_land()`，先在 `try` 外调用 `_ledger_exists()`；该函数直接执行 `Path.is_file()`。Python 3.12 下，root 可访问而 `ledger/current.jsonl` 元数据查询遭遇 `PermissionError` 时，异常穿透至 `main()`。`tick` 的第 1079、1086 行和 `argue` 的第 1186 行存在同类调用。
- **影响：**CLI 输出 Traceback、退出 1，违反内部故障应为 `E_INTERNAL`／exit 3 的合同，`--json` 输出也丢失。此次审计修补未覆盖这些正常业务路径。
- **最小修法：**将这些存在性检查纳入异常处理，文件系统故障经 `_ledger_refusal(..., as_json=args.json)` 映射；补充授权调用遇到 `PermissionError` 时的退出码、首行和 JSON 断言。不要将查询失败当作账本不存在。

六问复核：

| 项目 | 结果与证据 |
|---|---|
| 四个 case 真判 | c1–c4 有实质断言，含坏占位、文件快照和真实 parser；[测试:59](/F:/codist/tests/test_m6_review.py:59) |
| 能力表／越权拒 | 事件角色取自既有账本能力表；[review_schema.py:96](/F:/codist/src/codist/review_schema.py:96) |
| run/tick、root/artifact | 符合 §4.1；artifact 字节读取不依赖 root；[review.py:245](/F:/codist/src/codist/review.py:245) |
| 惰性接口 | 缺失、签名及返回结构错误均有退 2 并点名路径；[review.py:538](/F:/codist/src/codist/review.py:538) |
| 评审只读 | 独占创建、硬链接发布；无删除或覆盖既有文件调用；[review.py:860](/F:/codist/src/codist/review.py:860) |
| 基线 | 独立复算：原 366 条及顺序不变，追加 24 条，总数／ratchet 均为 390，摘要与冻结常量一致 |

payload 与既有账本形状相符；夹具边界未发现问题；未引入 `codist.ledger` 模块依赖。

本轮仅静态审查与基线复算，未修改文件、未运行测试套件。