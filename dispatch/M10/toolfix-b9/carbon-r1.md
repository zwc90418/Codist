fail

ARCH 命令行的原旁路已关闭，PRD 也已做到锁内判门与入账同刻。仍有两处阻塞收口：ARCH 的共用提交函数可跳过收据校验，图纸写入口仍可按生效前时点判门、在生效后入账。**图纸时钟应进下一轮修复。**

### P0

- **ARCH 提交函数把“传了 `at`”当作“已核收据”。** `_commit_registration` 只有在 `at is None` 时才判断生效点并核收据。持锁调用方显式传入生效后的 `at`，即使没有收据，只要其余注册检查通过，仍可写快照并追加 `arch.registered`。当前 CLI 在调用前已判门，当前督导调用也未传 `at`，但这个供两处生产代码复用的函数仍留有 L1③ 明确要求排除的旁路。最小修法是让两处调用共用一个锁内注册入口，由该入口取时、按夹具开关判门，再用同一时点追加事件。移除 `at is None` 对是否核收据的控制。 [arch_register.py:393](F:/codist/src/codist/arch_register.py:393) · [arch_register.py:410](F:/codist/src/codist/arch_register.py:410) · [arch_register.py:470](F:/codist/src/codist/arch_register.py:470) · [supervisor.py:151](F:/codist/src/codist/supervisor.py:151)

### P1

1. **图纸注册与升版仍可跨生效点放行。** `drawing register` 把调用方 `--now` 传给锁内校验，随后追加 `drawing.validated` 时省略 `at`，由账本另取当前时间。普通 `amend` 同样用调用方时点判门，提交时再取 `utc_now_ms()`。因此，无 `arch@3`、其余注册条件均满足时，生效前的 `--now` 可让无收据的新版本在生效后入账。`amend --apply` 虽使用宿主时钟，锁内复核与提交仍分别取时。最小修法是在每条写路径拿锁后取一次 `moment`，传给最终校验和 `_commit`／`_amend_commit`，幂等重放沿用原事件 `at`。影响面包括图纸注册、两种升版路径，以及复用 `check_file` 的督导代签。 [drawing.py:383](F:/codist/src/codist/drawing.py:383) · [drawing.py:492](F:/codist/src/codist/drawing.py:492) · [drawing.py:826](F:/codist/src/codist/drawing.py:826) · [drawing.py:839](F:/codist/src/codist/drawing.py:839) · [drawing.py:880](F:/codist/src/codist/drawing.py:880) · [supervisor.py:166](F:/codist/src/codist/supervisor.py:166)
2. **督导代签 ARCH 会误拒有效收据。** 督导在锁内先调用 `load_text(..., review_snapshot=raw)`，遗漏 `review_at`。纯内存核对中，同一组有效的生效事件和宿主绑定，在实际生效时点能解析出执行摘要和作者，传 `None` 则要求收据却取不到两项绑定。绑定校验因此拒绝，督导在进入提交函数前就返回。最小修法可与 P0 一并完成，让代签草稿和签后机器块在同一锁内时点只过一次收据门，并补一条生效后持有效收据代签成功的正例。 [supervisor.py:150](F:/codist/src/codist/supervisor.py:150) · [arch_register.py:75](F:/codist/src/codist/arch_register.py:75) · [review_inputs.py:123](F:/codist/src/codist/review_inputs.py:123) · [doc_receipt_binding.py:314](F:/codist/src/codist/doc_receipt_binding.py:314)

### P2

- **定向回归文件漏出 11 文件交付清单。** 施工报告的 C-1 至 C-3 引用 `tests/test_document_registration_cutover.py`，该文件当前为未跟踪状态。只按题面的 `git diff -- src/codist tests` 交付，会遗漏这 8 个用例。最小修法是把该文件列入交付清单，并在收口提交中纳入。 [report.md:33](F:/codist/dispatch/M10/toolfix-b9/report.md:33) · [test_document_registration_cutover.py:35](F:/codist/tests/test_document_registration_cutover.py:35)

本次独立核对使用只读 diff、源码、已有测试输出及纯内存函数调用。套件通过数沿用督导和施工记录，未重跑整包。

| 判据 | 结果 | 核对结论 |
|---|---|---|
| L1 | ❌ | CLI 生效后带开关会拒绝且不入账，生效前会输出 `W_ARCH_PRE_EFFECTIVE_FIXTURE` 和“生效前夹具通道”。共用提交函数未满足③。 |
| L2 | ✅ | 无 `arch@3` 时，PRD 和图纸在切点前均跳过文档收据门，从切点起均调用共享门并传回拒绝。`code` 在切点前后均不启用该策略。 [prd.py:402](F:/codist/src/codist/prd.py:402) · [drawing_arch_pin.py:493](F:/codist/src/codist/drawing_arch_pin.py:493) |
| L3 | ❌ | PRD 写入口忽略历史 `--now`，锁内 `moment` 同时用于收据门和 `prd.registered.at`。图纸的 `drawing.validated` 仍可与判门时点分离。 [prd.py:435](F:/codist/src/codist/prd.py:435) · [prd.py:493](F:/codist/src/codist/prd.py:493) · [prd.py:499](F:/codist/src/codist/prd.py:499) |
| L4 | ❌ | “无新漏”未过。其余子项通过：生效点复用 `review_inputs` 单一实现，两条码与 fixture 同步、拒绝码的 fix 可执行，未见新增异常处理吞掉拒绝。全部预算达标，含 `review_record_gate.py` **396/400**。禁写集无变更，`git diff --check` 通过。 [review_inputs.py:133](F:/codist/src/codist/review_inputs.py:133) · [codes.py:60](F:/codist/src/codist/codes.py:60) · [emitted-codes.json:273](F:/codist/tests/fixtures/emitted-codes.json:273) |