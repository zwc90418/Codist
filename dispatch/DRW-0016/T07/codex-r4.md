P0=0 P1=1 P2=1

1. **[P1] 不同幂等键可以覆盖同一份反证文件。**  
   位置：[review.py:1020](/F:/codist/src/codist/review.py:1020)、[review.py:978](/F:/codist/src/codist/review.py:978)、[review.py:1091](/F:/codist/src/codist/review.py:1091)。  
   证据：`review_id` 只做 `strip()`，随后直接拼路径；幂等查找却比较原字符串。同一 `fid=F-01`，分别使用 `review_id=RV`、`review_id=RV/.`，最终都写 `reviews/RV/argue/F-01.md`，但会追加两条不同键的事件。第二次覆盖第一次反证，之后重放任一键又会切换文件内容。账本锁不能消除这种路径碰撞。  
   影响：既有反证被另一事件覆盖，事件与文件无法保持一一对应。  
   最小修法：统一标识符校验和路径映射，拒绝路径分隔符、`.`/`..` 等别名，并处理 Windows 大小写碰撞；补双键同路径的拒绝回归。

2. **[P2] 新增“锁冲突”测试没有覆盖实际锁冲突或并发交错。**  
   位置：[test_m6_review.py:293](/F:/codist/tests/test_m6_review.py:293)。  
   证据：测试在 `Ledger.append()` 注入 `LedgerBusy`；此时 `command_argue` 已经成功取得锁。后续也只有顺序重试，没有第二个写者或同步屏障。即使删掉外围锁、保留先 append 后写文件，这组断言仍不能证明串行化成立。  
   影响：r3 的核心竞争路径没有回归保护，不满足 R18 的关键竞争测试要求。  
   最小修法：增加独立进程持真实锁的用例，以及受控 A/B 交错；断言 B 退 4 时不改 A 的恢复材料，重试后只有一条事件且文件理由跟随账本。

r3 五项逐条核销：

| r3 项目 | 结论与源码证据 |
|---|---|
| `.pending` 锁外写入 | **已核销原实现缺陷**：[1044](/F:/codist/src/codist/review.py:1044) 起锁内完成查找、落账和发布；测试缺口见上项。 |
| `.pending` 链接 | **已核销**：[1045](/F:/codist/src/codist/review.py:1045) 检查两条路径及硬链接，使用独占临时文件替换。 |
| 重放不验哈希链 | **已核销**：[974](/F:/codist/src/codist/review.py:974) 使用 `verified_events()`；其实现先验证全链再返回列表。 |
| argue 异常出口 | **已核销所指事务块缺陷**：[1092](/F:/codist/src/codist/review.py:1092) 覆盖四类出口并传递 `args.json`。 |
| 清理抢首行 | **已核销 argue 分支**：[1094](/F:/codist/src/codist/review.py:1094) 先输出原错误，再清理并返回原退出码。 |

六问复核：

1. 四个 case 均有实质断言；无 skip、空断言或 c2 自我循环。并发覆盖不足见上述 P2。
2. 能力判据集中；实际消费 `writes` 和 `ledger_event()`，越权角色被拒。
3. run/tick 参数及 root 语义符合 §4.1：默认 `"."`，artifact 从 cwd 读取，相对 root 只拼接一次。
4. 惰性接口缺失、调用签名不符、返回结构不符均有点名拒绝路径，退 2。
5. run 有目录、链接/junction、硬链接检查及原子替换；四个落账命令经过能力表。**argue 一致性仍受上述 P1 阻塞。**
6. 独立比较确认：原 366 项内容和顺序不变，仅追加 24 项；`ratchet.total=390`，两个计数断言均为 390。重算摘要为 `170a4c03fc88a585cf048638ac4cf4a2422f194fcdfefebab8a8c9c9a45117f0`，与冻结常量一致。

额外检查：所审出口具备拒绝 2／内部 3／锁冲突 4／用法 2 及 JSON 分支；payload 对齐既有形状，waive 校验 operator 授权来源，tick 要求三段非负整数 `retry_after`。夹具仅新增六个子目录；Git 未显示禁改目录及 `p2-debt` 改动；未引入 `ledger`／`codist.ledger` 导入。

本轮仅静态评审，未修改文件、未运行测试套件。