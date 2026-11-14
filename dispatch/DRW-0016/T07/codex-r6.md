P0=0 P1=1 P2=0

1. **[P1] 父目录 TOCTOU 仍可覆盖制品；r5 此条未核销。**  
   位置：[review.py:766](F:/codist/src/codist/review.py:766)、[review.py:802](F:/codist/src/codist/review.py:802)。  
   **证据**：目录校验结束后、首次取 identity 前，若把 `reviews/` 换成指向制品目录的 junction/symlink，`_dir_identity()` 会绑定该链接自身，且没有检查它必须是普通目录。`check_path_links()` 不检查容器本身。随后 `mkstemp`、`os.replace` 都沿链接操作；发布前 identity 仍相同，发布后的 `resolve()` 才发现越界并退 3，此时 `--report reviews/victim.md` 已能覆盖制品目录的 `victim.md`。  
   **影响**：返回失败不能撤销制品覆盖，违反评审只读合同。  
   **最小修法**：将校验、临时文件创建、发布及清理绑定到不可被重定向的目录句柄；Windows 需同时阻止目录在操作期间被重命名替换。不能只增加路径复检。补充“首次绑定 identity 前换成 junction/symlink”的受控回归。

r5 另一条：

- **P2 已核销**：[review.py:1086](F:/codist/src/codist/review.py:1086) 仅空串使用默认值，其余原始参数进入 `_slug_problem`；[test_m6_review.py:388](F:/codist/tests/test_m6_review.py:388) 已包含 `" RV"`、`"RV "`、全空白，并断言退出 2 和 `E_FIELD_OUT_OF_RANGE`。

六问复核：

| 核项 | 结论 |
|---|---|
| 四个 case 真判 | 均有实际断言；目录替换回归确实执行 rename/mkdir，并检查非零退出、制品不变、新目录无报告，但仅覆盖换成空目录的时序 |
| 能力表与越权拒绝 | 判据集中，落账角色复用既有能力表 |
| run/tick、root/artifact | 符合 §4.1；artifact 不从 root 解析 |
| 惰性接口错误 | 缺失、调用签名不符、返回结构错误均有退出 2、点名接口的路径 |
| 只读与并发一致性 | 子目录确实拒绝；run 发布前后有 identity 检查；argue 两级检查均在锁内。整体仍受上述 P1 阻断 |
| 基线 | 独立重算确认原 366 条及顺序不变，追加 24 条，总数 390，摘要与冻结常量一致 |

退出码、首行、`--json`、既有账本 payload 形状及夹具边界未发现其他问题；未引入 `codist.ledger` 依赖。

本轮仅静态审查，未修改文件，未运行测试套件。