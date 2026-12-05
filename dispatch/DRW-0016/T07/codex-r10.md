P0=0 P1=0 P2=1

**r9 P2：已核销。** 正常账本上的越权申请已接入 `_record_denial`；无事件或无账本时跳过。审计仍经 `Ledger.append()` 的能力表与形状校验，未直接写 JSONL。四条拒绝记录及“无目标事件”的断言见 [test_m6_review.py:350](/F:/codist/tests/test_m6_review.py:350)。

1. **[P2] 审计前置检查异常仍会掩盖原始拒绝。**  
   位置：[review.py:502](/F:/codist/src/codist/review.py:502)。

   **证据：**`_ledger_exists(root)` 位于第 510 行 `try` 之前，内部调用 `Path.is_file()`（第 713 行）。在 Python 3.12 下，若 `<root>/ledger` 无访问权限、查询 `current.jsonl` 元数据抛出 `PermissionError`，异常会直接穿透 `_common()` 和 `main()`；现有 `except Exception` 捕获不到。

   **影响：**越权命令原应返回 `E_CAPABILITY`／exit 2，却变成未捕获异常；首行与 `--json` 拒绝输出也丢失，新增了审计失败面。

   **最小修法：**将账本存在性检查及审计准备一起纳入尽力而为的 `try`。补充存在性检查、审计写入分别抛异常的回归，断言仍返回原拒绝码、exit 2 和合法 JSON。

| 六问 | 复核结果 |
|---|---|
| 四个 case 真判 | 均有实际断言；本轮未运行 |
| 能力表／越权拒绝 | 角色源统一，目标事件被拒；异常保底存在上述 P2 |
| run/tick §4.1 | 参数符合；artifact 不随 root 改变 |
| 惰性接口 | 缺失、签名不符、返回结构错误有退 2 并点名路径 |
| 评审只读 | 独占创建、硬链接发布，无删除或覆盖既有文件调用 |
| 基线 | 独立复算：原 366 条及顺序不变，追加 24 条；总数与 ratchet 均为 390，冻结摘要一致 |

其余 payload 形状、夹具边界未发现新增问题；未引入 `codist.ledger` 模块依赖。仅只读检查与基线复算，未修改文件、未运行测试套件。