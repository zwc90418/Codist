P0=0 P1=3 P2=2

1. **[P1] `argue` 的 `.pending` 首次写入仍在锁外，并发可使事件与文件不一致。**  
   位置：[review.py:1028](/F:/codist/src/codist/review.py:1028)、[review.py:1036](/F:/codist/src/codist/review.py:1036)、[review.py:1065](/F:/codist/src/codist/review.py:1065)。  
   证据：A 写入理由 A、取得锁并落账；B 随后在锁外把同一 `.pending` 覆盖成理由 B，获取锁失败退 4；A 再发布该文件并退 0。最终账本记录 A，反证文件却是 B。现有测试仅做顺序重放，未覆盖此交错。  
   影响：r2 的事务/并发问题仍成立，违反 R7/R18。  
   最小修法：取得锁后才创建、写入或清理共享恢复文件；锁失败不得触碰其他调用的恢复材料。补上述交错的并发断言。

2. **[P1] `argue` 未检查 `.pending` 的链接属性，可在落账前覆盖制品或既有反证。**  
   位置：[review.py:1010](/F:/codist/src/codist/review.py:1010)、[review.py:1025](/F:/codist/src/codist/review.py:1025)、[review.py:1045](/F:/codist/src/codist/review.py:1045)。  
   证据：路径检查只覆盖最终 `F-01.md`；实际原地写入的是 `.F-01.md.pending`。预先将后者硬链接或符号链接到另一份制品、账本或既有反证，`pending.write_text()` 就会截断共享目标；之后即使锁冲突，覆盖已经发生。  
   影响：写入边界仍可逃逸，失败也不能保证旧反证不变。  
   最小修法：恢复文件同样执行链接、类型和硬链接检查；使用独占创建的临时文件及原子替换，禁止直接截断已有 `.pending`。

3. **[P1] `argue` 重放把未经哈希链验证的事件当作权威。**  
   位置：[review.py:1037](/F:/codist/src/codist/review.py:1037)、[ledger_store.py:184](/F:/codist/src/codist/ledger_store.py:184)、[ledger_store.py:148](/F:/codist/src/codist/ledger_store.py:148)。  
   证据：`find_event()` 使用 `events()`，后者明确只验证结构与序号连续性，不检查哈希链。修改既有争议事件的 `reason`、保留旧 hash，重放仍会命中，并将被修改的理由发布到反证文件后返回成功；`locked()` 本身也不验证账本。  
   影响：损坏账本中的内容被传播为有效反证。  
   最小修法：在同一锁内从 `verified_events()` 查找幂等事件，验证成功后才写恢复文件；补篡改 reason、保留旧 hash 的拒绝反例。

4. **[P2] `argue` 缺少普通异常及 `EnvelopeError` 的统一出口，仍可能裸异常且无 JSON。**  
   位置：[review.py:1066](/F:/codist/src/codist/review.py:1066)、[review.py:1218](/F:/codist/src/codist/review.py:1218)。  
   证据：事务块只捕获 `LedgerBusy`、`LedgerError`、`OSError`；`EnvelopeError` 独立继承 `Exception`，普通内部异常也不会进入 `_ledger_refusal()`。例如将现有 `NotLedger` 反例施加到 argue 的 `Ledger.append()`，异常直接逃出 `main()`。现有反例只覆盖 request（[test_m6_review.py:332](/F:/codist/tests/test_m6_review.py:332)）。  
   影响：内部故障不能保证退出 3，`--json` stdout 为空，stderr 首行可能是 Traceback。  
   最小修法：补完整异常边界，统一调用 `_ledger_refusal(..., as_json=args.json)`；按是否已落账决定恢复材料的保留策略。

5. **[P2] 清理失败仍会抢占原始拒绝的首行错误码。**  
   位置：[review.py:1068](/F:/codist/src/codist/review.py:1068)、[review.py:102](/F:/codist/src/codist/review.py:102)。  
   证据：捕获 `LedgerError` 后先 `_discard(pending)`，再输出账本拒绝。若 unlink 因权限或占用失败，首行先输出 `E_INTERNAL:`，随后才输出原始账本码，最终却退出 2。  
   影响：清理异常虽不再抛出，但仍破坏原始错误的首行协议。  
   最小修法：先输出并保存原始拒绝结果，再清理、追加诊断，最后返回原退出码。

r2 六项逐条核销：

| r2 项目 | 本轮结论 |
|---|---|
| 相对 root 重复拼接 | **已核销**。[review.py:249](/F:/codist/src/codist/review.py:249) 统一生成绝对路径；[test_m6_review.py:130](/F:/codist/tests/test_m6_review.py:130) 有相对 root 成功写报告断言。 |
| run 硬链接覆盖其他文件 | **已核销**。[review.py:378](/F:/codist/src/codist/review.py:378) 检查 nlink，第 724 行起使用独占临时文件及 replace；新增硬链接反例。argue 的恢复文件另见问题 2。 |
| argue 事务/并发 | **未核销**。落账和发布已共锁，但首次写共享 pending 仍在锁外，见问题 1。 |
| JSON 错误出口 | **未核销**。三个输出器已补 JSON，request 锁拒绝路径成立；argue 仍存在问题 4。 |
| 清理异常 | **未核销**。裸 OSError 已捕获，但首行错误码仍可能被清理诊断覆盖，见问题 5。 |
| `.code` 冒充账本拒绝 | **已核销**。[review.py:620](/F:/codist/src/codist/review.py:620) 同时检查异常类型和登记码；普通异常进入该函数时返回 `E_INTERNAL`/3。 |

六问及额外核对：

1. **四个 case 均有实际断言，无 skipTest、空断言或原 c2 自我循环。** 见 [test_m6_review.py:57](/F:/codist/tests/test_m6_review.py:57)、第 81、150、345 行；c4 经 [doctor.py:680](/F:/codist/src/codist/doctor.py:680) 捕获真实 parser，第 690 行实际解析。并发、pending 链接及异常遗漏未被这些断言覆盖。
2. **能力判据集中且实际消费。** [review_schema.py:105](/F:/codist/src/codist/review_schema.py:105) 定义能力，角色取自账本表；处理器实际检查 `writes` 并取得 `ledger_event()`。物理写入漏洞见上。
3. **run/tick 参数及 root 语义符合合同。** [review.py:146](/F:/codist/src/codist/review.py:146) 默认 `"."`；[review.py:199](/F:/codist/src/codist/review.py:199) 按 cwd 读取 artifact；相对 root 已修复。
4. **惰性接口的缺模块、缺函数、调用签名和顶层返回结构有明确拒绝。** [review.py:421](/F:/codist/src/codist/review.py:421)、[review.py:442](/F:/codist/src/codist/review.py:442) 点名接口并退 2；内部普通异常退 3。`tick` 在第 501 行要求恰好三段非负整数，排除 bool。
5. **reviewer 的落账权限被拒，但 argue 的物理边界和一致性未通过。** request/argue payload 与 [ledger_shapes.py:171](/F:/codist/src/codist/ledger_shapes.py:171)、第 202 行相符；waive 在 [review.py:1122](/F:/codist/src/codist/review.py:1122) 要求 operator 授权来源，并使用既有构造器及账本入口。
6. **基线通过独立复算。** 原 366 项内容、顺序不变，仅追加 24 项；`ratchet.total=390`，两个计数断言均为 390。摘要为 `170a4c03fc88a585cf048638ac4cf4a2422f194fcdfefebab8a8c9c9a45117f0`，与冻结常量一致。

夹具仅新增指定六个子目录，custom 无合法占位；Git 未显示 `p2-debt/` 或 `prd/ arch/ drawings/ ledger/ reviews/ skills/` 改动。新模块未引入 `ledger` / `codist.ledger` 入口依赖。

本轮未修改文件、未运行测试套件或 closure；历史上是否对真实根运行过 closure，静态材料无法证明。