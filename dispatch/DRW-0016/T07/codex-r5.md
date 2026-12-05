P0=0 P1=1 P2=1

1. **[P1] 写前复检仍不能阻止父目录被并发替换后逃逸。**  
   位置：[review.py:734](F:/codist/src/codist/review.py:734)、[review.py:756](F:/codist/src/codist/review.py:756)。  
   证据：复检后，`mkdir`、`mkstemp`、`os.replace` 仍重新解析路径。若此时把 `reviews/sub` 换成指向制品目录的 junction/symlink，`--report reviews/sub/victim.md` 就会在该目录创建临时文件并替换 `victim.md`。原子替换只保护最终文件，不保护父目录。  
   影响：评审可覆盖制品，违反只读边界；`argue` 的发布路径也存在同类窗口。  
   最小修法：创建、发布均绑定已验证且受保护的目录句柄，阻止父目录重定向；补受控目录替换回归。增加一次路径复检不足以关闭窗口。

2. **[P2] `review_id` 的首尾空白在校验前被吞掉。**  
   位置：[review.py:1043](F:/codist/src/codist/review.py:1043)。  
   证据：先执行 `args.review_id.strip() or "argue"`，再调用 `_slug_problem`。因此 `"RV "`、`" RV"` 会作为 `RV` 接受，全空白会变成默认 `argue`，没有按本轮合同退 2。  
   影响：承诺的空白／尾空格拒绝未实现；虽然不会再产生两条事件覆盖同一路径，但非法输入仍可落账。  
   最小修法：对原始参数校验，仅对真正省略的参数应用默认值；补首尾空白及全空白断言。

r4 核销：

- **P1 已核销原覆盖缺陷**：路径、`.pending` 和事件查找均使用 `casefold()`；`RV/.`、尾点和设备名有拒绝路径。空白拒绝残留单列为上述 P2。
- **P2 已核销**：[test_m6_review.py:295](F:/codist/tests/test_m6_review.py:295) 使用独立进程和真实 `Ledger.locked()`；就绪信号在取锁后写入，断言 B 退 4、旧反证和 `.pending` 不变，后续检查仅一条事件及账本 reason 优先。

六问复核：四个 case 有真实断言；能力判据集中且越权拒绝；run/tick 参数及 root/artifact 语义符合 §4.1；惰性接口缺失、调用签名不符和返回结构错误均有退 2 路径。只读边界仍受上述 P1 阻塞。基线已独立重算：原 366 条内容及顺序不变，只追加 24 条，总数 390，摘要与冻结常量一致。

退出码、首行及 `--json` 分支、事件 payload 与既有形状静态核对未见其他问题；既有夹具无修改，未引入 `codist.ledger` 依赖。

本轮未修改文件、未运行测试套件。