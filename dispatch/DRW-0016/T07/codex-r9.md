P0=0 P1=0 P2=1

**r8 P1：已核销。** 报告通过 [review.py:832](/F:/codist/src/codist/review.py:832) 独占创建；pending 通过 [review.py:1215](/F:/codist/src/codist/review.py:1215) 独占创建；发布通过 [review.py:150](/F:/codist/src/codist/review.py:150) 的 `os.link`。成功、拒绝和异常分支均无删除调用；`os.replace` 只剩说明文字。原报告覆盖、pending 覆盖、清理误删三项均已核销。

目录检查不是原子锁定：替换目录仍可能留下新增目录、完整或部分报告、pending 或硬链接，甚至落在替换后的目录中；但这些操作不会覆盖或删除既有文件。`run` 不写账本；`argue` 在绑定前可能已经追加事件并更新账本元数据（[review.py:1195](/F:/codist/src/codist/review.py:1195)），因此不能宣称失败时账本字节完全不变。

1. **[P2] 越权事件申请提前返回，绕过既有拒绝留痕。**  
   位置：[review.py:1012](/F:/codist/src/codist/review.py:1012)。

   **证据：**对合法账本执行 `request --actor worker`，`_common()` 得到 `E_CAPABILITY` 后直接 `_emit()` 返回，未进入 `Ledger.append()`；`tick/argue/waive` 同样提前返回。既有审计位于 [ledger_store.py:319](/F:/codist/src/codist/ledger_store.py:319)，因此不会产生 `capability.denied`。[REQ-03 原文](/F:/codist/prd/PRD-0001.md:122) 明确要求被拒的发起动作也留痕。

   **影响：**越权确实被拒，但事件申请的审计记录缺失。

   **最小修法：**将落账类命令的权限拒绝接入统一的拒绝审计路径，复用既有能力表与账本审计机制，保持原拒绝码；补充“拒绝后无目标事件、恰有拒绝记录”的断言。

| 六问 | 复核结果 |
|---|---|
| 四个 case 真判 | 均有实际断言；未运行 |
| 能力表／越权拒绝 | 角色源统一、拒绝成立；留痕缺失见 P2 |
| run/tick §4.1 | 参数符合；artifact 从当前工作目录读取，不随 root 改变 |
| 惰性接口 | 缺失、签名不符、返回结构错误均有退 2 并点名路径 |
| 评审只读 | 原覆盖／删除漏洞已消除；目录竞态副作用如上 |
| 基线 | 独立复算：原 366 条及顺序不变，追加 24 条；总数、ratchet 均为 390，摘要匹配冻结常量 |

退出码、首行、`--json`、既有 payload 形状及夹具边界未发现其他问题；未引入 `codist.ledger` 依赖。

本轮仅静态阅读与基线复算，未修改文件、未运行测试套件。