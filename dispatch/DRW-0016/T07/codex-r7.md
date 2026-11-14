P0=0 P1=1 P2=0

1. **[P1] 父目录替换后，清理与 pending 写入仍可破坏既有文件。r6 P1：未核销，原来的最终报告覆盖窗口已堵。**

   **证据**：
   - [review.py:848](F:/codist/src/codist/review.py:848) 检测到目录变化后，仍调用 `_discard(temp_path)`；[review.py:137](F:/codist/src/codist/review.py:137) 按路径直接 `unlink`。若 `reviews/` 已换成指向制品目录的 junction，且该目录存在同名临时文件，删除的是制品目录中的文件。发布函数的 `finally` 也无条件走此清理。
   - [review.py:1269](F:/codist/src/codist/review.py:1269) 同样按路径删除 `.f-01.md.pending`：在正文比较通过后、删除前替换父目录，即可删除另一目录中的同名既有文件。
   - [review.py:1255](F:/codist/src/codist/review.py:1255) 仍使用 `os.replace(temp_path, pending)`。前置检查与替换之间没有目录句柄保护；若替换后的目录存在同名临时源与 pending，仍会覆盖后者。后置检查无法撤销破坏。

   **影响**：`os.link` 本身确实 no-clobber，但完整写入链仍不满足 REQ-127 的只读边界；返回失败不能恢复被删或被覆盖的文件。

   **最小修法**：将创建、发布、清理全部绑定到不可重定向的目录句柄；Windows 同时保护相关目录不被重命名替换。无法确认原目录时应保留临时文件，不能沿可疑路径清理。补充清理前换 junction、pending 替换前换 junction 的受控回归。

六问复核：

| 核项 | 结论 |
|---|---|
| 四个 case 真判 | 均有实际断言；新增回归覆盖绑定前 junction，未覆盖上述清理及 pending 窗口 |
| 能力表／越权拒绝 | 集中于 `review_schema.CAPABILITIES`，落账角色复用既有能力表 |
| run/tick §4.1 | 参数形状符合；artifact 从当前工作目录读取，不随 root 改变 |
| 惰性接口 | 缺失、调用签名不符、返回结构错误均有退出 2 并点名接口的路径 |
| 评审只读 | 最终报告发布不覆盖；完整流程仍受上述 P1 阻断 |
| 基线 | 原 366 条及顺序不变，追加 24 条，总数 390；独立重算摘要与冻结常量一致 |

r6 记录中已核销的空白标识符 P2：**保持已核销**。

退出码、首行、`--json`、账本 payload 形状及夹具边界未发现其他问题；未引入 `codist.ledger` 依赖。

本轮仅静态审查与数据核算，未修改文件，未运行测试套件。