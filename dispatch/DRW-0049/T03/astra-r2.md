**c2 的上一轮 P1 已关闭，c1–c7 未稀释。仍阻塞受理的是 W-02 的负例和 W-03 的目标边界，不是 T03 的七个方法。** 本次仅静态核对，未运行测试、未改文件、未写账本。

**P0：** 无。  
**P1：** 无。

**P2**
- **W-02：负例把三种输入写成同一码，绑定用例也没锁码。** `drawings/DRW-0049.md:276` 声称 `arch` 为 `null`、数组或含未知键都报 `E_TYPE_MISMATCH`。实际解析器只对前两种报该码；未知**顶层**键报 `E_FIELD_OUT_OF_RANGE`，`arch` **内部**未知键在无回调时通过解析，随后才由数值配置解析器拒绝。`tests/test_m10_ratchet_config.py:87` 只断言 `ConfigError` 类型，错码也能绿。**修法：** 保留解析边，把绑定 `E_TYPE_MISMATCH` 的负例收窄到 `null` 和数组，并逐例断言 `exception.code`；未知键按层级分开陈述。依据：`src/codist/ratchet_inputs.py:315`、`src/codist/arch_review.py:295`。
- **W-03：`E_CONFIG` 正确，`to` 仍不是发生拒绝的目标。** `drawings/DRW-0049.md:290` 指向 `arch_headroom#headroom`；实际 `arch check` 经 `line_limit_context` 直接调用 `arch_review.resolve_line_limit`。非法值在此抛出带 `fix`、无码的 `LineLimitError`，再由 CLI 封装为 `E_CONFIG`；只有成功分支才进入 `arch_headroom.check_line_limit`。**修法：** 将数值校验边指向真实解析权威，保留 c7 作为 CLI 封装错误码的证据，不改生产路径迁就图纸。依据：`src/codist/ratchet_inputs.py:325`、`src/codist/arch.py:54`。

**P3**
- **rev18 说明与机器块相反。** `drawings/DRW-0049.md:1250` 说已移除 T03 的 `allocation_valid` 权威，实际 `drawings/DRW-0049.md:1019` 仍保留，W-13 也明确直接消费它；`drawings/DRW-0049.md:14` 又仍称生产回放直接调用它。**修法：** 同步正文和变更说明为“W-07 负责生产回放，W-13 负责直接契约”，无需删除这条有意保留的测试边。

**通过项**
- **c2：删除生效配置等值核对，用例会红。** 请求增长 `661−450=211` 行，普通授权恰需行限 `422`；自报 `422` 的上界为 `661`，生效 `421` 的上界仅为 `660`。文件实测与 `from` 同为 `450`，普通授权又不受单次授权复用限制，所以前置审批不会代为拒绝。删掉 `src/codist/ledger_store.py:55` 的核对后，追加会成功，`tests/test_m10_ratchet.py:134` 首先因**没有抛异常**而失败；现有拒绝分支还核对 `E_LEDGER_SCHEMA` 及账本、HEAD 原始字节不变。
- **W-01/05、W-07、W-13：相符。** W-01 从 CLI 入口、W-05 从 EP-02 夹具进入同一真实 `arch check`，c7 精确断言 `E_CONFIG`、`block`、配置路径及 `fix`。W-07 的生产回放确实调用 `pick_allocation`，失效后由仓库检查报告 `E_ARCH_RATCHET_GROWTH`。W-13 的直接契约是布尔值：`tests/test_m10_ratchet.py:117` 断言有效为真，`tests/test_m10_ratchet.py:167` 和 `tests/test_m10_ratchet.py:178` 断言到期、撤销为假；增长码来自同一 c4 的回放断言，不是该布尔函数的返回码。
- **c1–c7：** EP-02 仍指向整模块，七个方法名与 PRD 逐一匹配。额度内外、普通与单次授权、硬顶、到期与撤销、实测行数与映射拒绝、基线不重算、非法配置与合法下界均保留原断言。夹具只替换时钟；配置、源码、ARCH 和账本均在临时根，未 mock 判定，也未读取实仓 `ledger/` 或 `arch/`。

**暂不受理（阻塞项：W-02 负例及错误码断言不实；W-03 数值拒绝目标仍指错）**