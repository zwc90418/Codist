fail

非 code 的 `review run` 已退役只靠探针生成正式报告的分支。阻塞验收的是注册端仍有绕过共享门的入口，且八条迁移中有五条的文档失败分支会被候选路径检查提前截断。以下结论来自只读 diff、调用链和两项纯内存抽查。未重跑测试套件，未写文件、Git 或账本。

### P0

- **G6 · ARCH 正式注册可以完全跳过收据门。** `arch register` 的 `--no-placeholder` 直接令 `require_review_record=False`。随后 `register_file` 将 `review_snapshot` 置空，跳过共享门；其余校验通过即可追加 `arch.registered`。该开关只在帮助文案中限定为夹具使用，文档生效事件对它没有约束。最小修法是在注册事务内按受信生效点判定，生效后的新版本无条件核收据，夹具参数也不能关闭该判定。[arch.py:163](F:/codist/src/codist/arch.py:163) · [arch_register.py:87](F:/codist/src/codist/arch_register.py:87) · [arch_register.py:404](F:/codist/src/codist/arch_register.py:404)

### P1

1. **G6 · PRD 和图纸仍依赖另一套生效点。** 当账本已有 `doc_review_effective@1`、尚无首条 `codist/arch@3` 注册事件时，PRD 的 `_review_gate` 直接返回空清单，图纸也在调用 `_review_findings` 前返回。这样，新对象缺收据仍能过这道门。最小修法是让文档生效策略独立决定是否调用共享门，把旧 ARCH 生效条件留给原影响面检查。[prd.py:403](F:/codist/src/codist/prd.py:403) · [drawing_arch_pin.py:500](F:/codist/src/codist/drawing_arch_pin.py:500) · [arch_impact.py:770](F:/codist/src/codist/arch_impact.py:770)

2. **G6 · 新注册可以按历史时点判门、按当前时点入账。** PRD 注册把调用方的 `--now` 传给共享门，实际追加 `prd.registered` 时却没有绑定这个时点。因此，一份符合旧规则的报告或占位可以按生效前时间通过，新注册事件则发生在生效后。最小修法是让写入路径在锁内用同一受信时点判门和入账，历史时点仍可用于只读重放。[prd.py:768](F:/codist/src/codist/prd.py:768) · [review_record_gate.py:205](F:/codist/src/codist/review_record_gate.py:205) · [prd.py:328](F:/codist/src/codist/prd.py:328)

3. **G3 · 候选事实重建明确失败，注册仍继续重放。** `document_replay_options` 没有检查 `build_inputs()["ok"]`。纯内存抽查中，传入带 `E_REVIEW_RECORD_STALE` 的失败结果，得到的是 `expected_inherited={}`、`expected_missing={}`、`expected_facts=None`。随后重放可从收据取回事实，权威重建失败本身没有进入注册 findings。最小修法是原样传播重建失败，在调用 `verify_document_receipt` 和签发读取凭据前返回 stale。[review_inputs.py:96](F:/codist/src/codist/review_inputs.py:96) · [review_checks.py:1031](F:/codist/src/codist/review_checks.py:1031) · [review_checks.py:1514](F:/codist/src/codist/review_checks.py:1514)

4. **G3 · delta 前版的读取凭据漏了原生会话判据。** 当前版传入 `require_native`，前版 `_verify_prior_node` 构造 `HostBinding` 时却沿用默认 `False`。因此，即便前版也属于生效后对象，只要有匹配的宿主摘要和其余材料，缺 `receipt_hash` 的成功行或 `custom-cli` 加 `declared` 的证明仍可能取得读取凭据，进而被继承。最小修法是将按前版对象解析出的策略随 `prior_claim` 传到底，在 `_load_binding` 前落实同一判据。[review_checks.py:1602](F:/codist/src/codist/review_checks.py:1602) · [doc_receipt_binding.py:193](F:/codist/src/codist/doc_receipt_binding.py:193) · [doc_receipt_binding.py:371](F:/codist/src/codist/doc_receipt_binding.py:371)

5. **G6 · 宿主 scope 的候选版本匹配不是严格类型匹配。** 非督导角色会被过滤，但 `doc_review_host` 对 `rev` 只做 Python 值比较。受信事件中形状错误的 `rev: true` 会匹配候选 `rev: 1`，使本应无效的作者或执行摘要绑定生效。最小修法是在消费两种版本化 scope 前校验各自形状，并要求候选版本是严格正整数。[review_inputs.py:36](F:/codist/src/codist/review_inputs.py:36) · [review_inputs.py:46](F:/codist/src/codist/review_inputs.py:46)

6. **G2 · 回退成功后，候选复读失败会丢掉首败报告。** 第一组失败、第二组成功后，若候选在最终复读时已不存在或不可读，`read_bytes()` 会在 `document_failures()` 之前抛错。CLI 返回非零，正式报告受到保护，但第一组的真实失败没有落盘。最小修法是把复读异常转成候选 stale finding，带着已有尝试走统一失败发布路径。[review_record_gate.py:86](F:/codist/src/codist/review_record_gate.py:86) · [review.py:852](F:/codist/src/codist/review.py:852)

7. **G4 · 五条迁移的退出码不能证明预期拒因。** 已逐条核对回执顺序。第 **1** 条明确断言 `E_BLOCK_MISSING`；第 **2** 条确实触发目录替换，且保留制品和目录断言；第 **7** 条按派工书改核 `candidate_axes` 的 rev1、declared、baseline。第 **3、4、5、6 的 drawing 段、8** 则把仓库候选传给临时 `--root`，先命中 `/artifact` 的 `E_CAPABILITY`。探针选组和摘要断言仍有效，但即使正式执行面错误接受 fake 或空答卷，这五条仍能绿。最小修法是将合法候选置于各自临时根，传有效 `--at`，再断言预期拒因和对应失败记录；保留现有探针、账本与 code 段断言。[review_record_gate.py:63](F:/codist/src/codist/review_record_gate.py:63) · [test_review_channel.py:300](F:/codist/tests/test_review_channel.py:300) · [test_review_channel.py:338](F:/codist/tests/test_review_channel.py:338) · [test_review_channel.py:573](F:/codist/tests/test_review_channel.py:573) · [test_review_channel.py:659](F:/codist/tests/test_review_channel.py:659) · [test_m8_review_formal_guard.py:24](F:/codist/tests/test_m8_review_formal_guard.py:24)

### P2

- **G2 · 多分片失败会给成功尝试也出具 fail 报告。** 纯内存抽查中，分片 1 成功、分片 2 失败，结果依次为 `(2, ok=False, fail)`、`(1, ok=True, fail)`。原因是有全局 finding 时会把所有成功行也加入失败列表。最小修法是把失败原因绑定到对应尝试，整次评审的失败另行记录。[review_inputs.py:119](F:/codist/src/codist/review_inputs.py:119)
- **G5 · 第 7 条迁移删去了一条解释性注释。** 原注释说明为什么要核对最终 `input.artifact.rev`。旧入口已退役，但新断言前没有保留这层意图。按本轮 G5 的文字口径，最小修法是在 `candidate_axes` 断言旁改写一句，说明已注册且字节未变的 rev1 为什么必须保持 baseline。[test_review_model.py:230](F:/codist/tests/test_review_model.py:230)

| 判据 | 结果 | 核对结论 |
|---|---|---|
| G1 退役闭环 | ✅ | 非 code 的 `review run` 进入文档执行器，未见恢复只探针正式报告的生产开关。 |
| G2 失败落点 | ❌ | 常规耗尽、`7 → 0` 回退和正式文件保护成立；候选复读异常会丢首败，多分片会误记成功尝试。 |
| G3 共享消费门 | ❌ | 当前版核对宿主摘要、作者和候选字节；重建失败传播及前版签发仍有缺口。 |
| G4 八条迁移 | ❌ | 八条均在，未见跳过或恒真断言。第 3、4、5、6、8 条的文档失败分支被根路径拒绝遮蔽。 |
| G5 禁写集与预算 | ❌ | 禁写集未见改动；两文件实测 **2089 / 1817** 行，未见新增多语句压行。解释性注释删去一条。末次状态另见未跟踪的 `dispatch/DRW-0056/T03/carbon-r1.md`，在禁写集外。 |
| G6 生效点 | ❌ | 非督导角色被过滤。按当前尚无生效事件的前提，未见因此误拒合法旧路径；生效后的注册旁路、判门时点和 scope 类型校验仍阻塞验收。 |