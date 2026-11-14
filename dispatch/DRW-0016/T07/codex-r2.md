P0=0 P1=3 P2=3

[P1] 相对 `--root` 被重复拼接，DRW-0019 的 `run` 示例会在调用通道前被拒。
  file: [src/codist/review.py:321](/F:/codist/src/codist/review.py:321)  
  证据：`report_path()` 已返回 `Path(root)/"reviews"/...`，第 321 行又拼接 `Path(root).resolve()`；实际写入的第 666 行重复同样操作。`--root tests/fixtures/review-channel/ok` 因而生成 `<root>/tests/fixtures/review-channel/ok/reviews/...`，随后被容器边界检查拒绝。  
  影响：不满足 DRW-0019 §4.1，EP-03、W-03/W-04 无法到达对应通道判据。  
  修法：在 `report_path()` 中统一返回绝对路径，root 只拼接一次，检查与写入共同消费该结果；补相对 root 的成功路径断言。

[P1] 硬链接检查只保护当前被评制品，仍可通过报告路径覆盖其他制品或账本。
  file: [src/codist/review.py:349](/F:/codist/src/codist/review.py:349)  
  证据：仅检查 `samefile(resolved, artifact_target)`。若 `reviews/out.md` 硬链接到另一份 PRD 或 `ledger/current.jsonl`，其路径仍在 reviews 内、不是 reparse point，也不与当前 artifact 同文件；第 678 行 `target.write_text()` 会截断共享文件。  
  影响：违反 REQ-127、AC-152/c3 的制品与账本只读边界。  
  修法：拒绝已有目标的多硬链接情形，并使用同目录临时文件原子替换，避免对共享文件原地写入；补链接到其他制品及账本的反例。

[P1] `argue` 的落账与发布仍无共同事务边界，并发及发布失败会留下事件与反证不一致。
  file: [src/codist/review.py:976](/F:/codist/src/codist/review.py:976)  
  证据：`Ledger.append()` 的锁在返回时释放（`ledger_store.py:323`）；随后才执行第 987 行 `os.replace()`。同一目标可出现“A 落账、B 落账并发布、A 发布”，最终文件内容与最新事件相反。发布失败时第 989 行删除临时文件，但已经追加的事件保留。  
  影响：R7/R18 要求的事务、并发一致性仍不成立；反证文件不能可靠对应账本事实。  
  修法：串行化同一反证目标的落账与发布，并建立可恢复发布流程；落账后的发布失败应保留恢复材料，重试不能重复追加事件。

[P2] `--json` 在账本拒绝及内部故障路径仍不输出 JSON。
  file: [src/codist/review.py:584](/F:/codist/src/codist/review.py:584)  
  证据：`_ledger_refusal()` 只打印 stderr，没有 JSON 参数；request/tick/argue/waive 的异常分支直接调用它。`_internal()` 同样只输出 stderr。用法错误也仅由 `ReviewParser.error()` 打印 stderr。  
  影响：`request --json` 遇到账本锁时 stdout 为空，消费者不能按统一 JSON 协议解析；r1 第 8 项未完全修复。  
  修法：让统一错误输出接受 JSON 模式与退出码，覆盖账本拒绝、内部故障和用法错误，同时保留 stderr 首行协议。

[P2] `argue` 清理临时文件的异常未捕获，仍可能输出裸 Traceback。
  file: [src/codist/review.py:982](/F:/codist/src/codist/review.py:982)  
  证据：第 973、982、989 行在异常处理分支中直接调用 `unlink(missing_ok=True)`；该参数只忽略文件不存在，权限错误或 Windows 文件占用仍会抛出 `OSError`。`main()` 没有兜底。  
  影响：账本锁冲突可能被清理异常覆盖，退出码不再是 4，首行也不再是 `E_LEDGER_BUSY:`。  
  修法：清理操作单独捕获异常，保留原始错误及退出码，并以受控诊断报告清理失败。

[P2] `_ledger_refusal()` 没有按异常类型识别账本错误，任意 `.code` 都能冒充业务拒绝。
  file: [src/codist/review.py:586](/F:/codist/src/codist/review.py:586)  
  证据：代码只检查 `getattr(exc, "code", "")` 是否非空，没有 `isinstance(exc, LedgerError)` 或码表校验。`tests/test_m6_review.py:250` 的 `Busy` 甚至直接继承普通 `Exception`。  
  影响：非账本内部异常若携带 `.code`，仍被映射为 2/4，且可能输出未登记错误码；不符合本轮第 7 项声明及 R6。  
  修法：显式识别 `LedgerError`，其余异常映射为 `E_INTERNAL`/3；测试使用真实 `LedgerBusy`，另加带 `.code` 的普通异常反例。

r1 九项逐条复核：

1. **链接逃逸：未核销。** 容器 symlink/junction 检查已加入（`review.py:262`），硬链接仍有上述漏洞。另有 `argue` 在第 942 行先 resolve、再检查链接，不能证明原始路径上的链接全部被拒。
2. **backoff 结构：已核销。** `review.py:441` 校验 due 数组、每项非空 ID、恰好三段非负整数，排除 bool；第 882 行拒绝有任务但无账本。
3. **账本拒绝覆盖反证：该具体失败路径已核销。** `review.py:975` 落账成功后才发布，测试第 249 行检查旧文件保留；但事务问题尚有上述 P1。
4. **通道码登记：已核销。** `review.py:517` 使用登记表，第 539 行拒绝 CR/LF 消息，第 545 行输出接口字段错误。
5. **能力表消费：已核销。** `review.py:625、836、856、918、1013` 检查写入许可；四个落账命令均取 `ledger_event()`，waive 第 1054 行使用已检查 actor。
6. **c2 自我循环：已核销。** `test_m6_review.py:81` 使用四个合同字面值，第 93 行加入匹配 drawing type 的坏占位反例。
7. **CLI 错误边界：部分修复，未核销。** 参数错误首行已统一（`review.py:108`）；清理异常和异常分类仍有上述 P2。
8. **JSON 输出：部分修复，未核销。** 七个成功分支均独立输出 JSON，`_emit` 拒绝分支也正确；账本及内部错误分支仍遗漏。
9. **D-04 顶层 README：已核销。** 文件已不存在；说明位于 `custom/NOTES.md:1`，生成器第 65 行只写该目录内说明。

六问结论：

1. **四个 case 都有实际断言，未发现 skipTest 或空断言。** c1 位于测试第 54 行；c2 第 78 行；c3 第 127 行检查拒绝及文件快照，但尚未覆盖上述硬链接漏洞；c4 第 272 行调用 doctor，后者在 `doctor.py:680、690` 捕获并调用真实 parser。未运行这些测试，不能宣称当前全绿。
2. **能力判据集中，写入与事件已实际消费能力表。** `review_schema.py:105、215、245` 分别定义能力、检查 writes、取得事件；未发现 `review.py` 另建角色许可表或事件映射表。
3. **参数声明、默认 root 和 artifact 读取语义正确，报告路径实现不合格。** `review.py:125` 默认 `"."`，第 183 行按 cwd 读取 artifact；相对 root 的报告路径存在上述 P1。
4. **缺模块、缺函数、调用签名不兼容及返回结构错误均有拒绝路径。** 见 `review.py:392、412、487`；backoff 深层结构另由第 441 行检查。接口调用内部异常走 3，不静默放行。
5. **逻辑权限限制有效，物理写入边界仍不完整。** reviewer 不能执行落账命令，worker 经 argue 入口申请；硬链接仍可使 run 写到制品或账本。账本拒绝通常保留原反证，但发布事务及错误清理仍有缺口。
6. **基线核对通过。** 对照 HEAD，原 366 项内容、顺序不变，仅追加 24 项；从 parser 声明复算为模块 1＋子命令 7＋旗标 16，逐项匹配新增记录。`ratchet.total=390`，两个计数断言均为 390；按规范序列化独立重算摘要为 `170a4c03fc88a585cf048638ac4cf4a2422f194fcdfefebab8a8c9c9a45117f0`，与冻结常量一致。

补充核对：request/argue 的 payload 与 `ledger_shapes.py:171、202` 相符；waive 使用 `ledger_core.py:406` 的构造器，并在 `review.py:1036` 要求 operator 授权来源。夹具仅新增指定六个子目录，custom 无合法占位；Git 未显示 `p2-debt/` 或真实 `prd/ arch/ drawings/ ledger/ reviews/ skills/` 的改动。新模块依赖 `ledger_core/ledger_store`，未引入 `ledger`/`codist.ledger` 入口依赖。

本次未修改文件、未运行测试套件或 closure；历史上是否对真实根执行过 closure，现有静态材料无法证明。