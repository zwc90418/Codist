**P0：无。**  
**P1：无。**  
**P2：无。** 上轮两项阻塞均已关闭。  
**P3：图纸仍有两处文字未同步，不阻塞 T03。**
- `drawings/DRW-0049.md:8` 仍写 EP-01 的 `resolution_by: [T01]`，rev19 说明 `drawings/DRW-0049.md:1266` 又称 `EP-*` 未动；应统一为机器块中的 `[]`。
- §T01.2 已改对，但 D-07 的 `shape` 和 `reason`（`drawings/DRW-0049.md:507`、`drawings/DRW-0049.md:513`）仍把生产路径写成将 payload 喂给 `allocation_valid`，应同步为 `pick_allocation`。

**四项核对**（仅静态核对，未跑测试、未改文件、未写账本）：
- **W-02：通过。** `tests/test_m10_ratchet_config.py:89` 为 `arch:null`、`arch:[]`、顶层 `other` 分别列出 `E_TYPE_MISMATCH`、`E_TYPE_MISMATCH`、`E_FIELD_OUT_OF_RANGE`，第 97 行在每个子例内断言 `raised.exception.code`。无回调时解析器放行 `arch` 内部未知键，随后由域解析器拒绝（`src/codist/ratchet_inputs.py:317`、`src/codist/arch_review.py:295`）。
- **W-03：通过。** `to` 指向实际检查类型和下界的 `arch_review.resolve_line_limit`；该层抛带 `fix`、无码的 `LineLimitError`，CLI 才封装 `E_CONFIG`。`negative_case` 说明了分层，`negative.error_code` 对应 c7 实际断言的 CLI 码（`drawings/DRW-0049.md:295`、`src/codist/arch.py:42`、`tests/test_m10_ratchet.py:244`）。
- **EP-01：机器块自洽。** 从 W-01 到 `arch#line-limit-surface`，只沿 W-02、W-03 分别到 `agents_config#arch-section`、`arch_review#resolve_line_limit`。三个符号均列在 T02 的 `authority_of`（`drawings/DRW-0049.md:764`）；W-05 是从 EP-02 汇入，不是 EP-01 的出边。外部属主确实为空。
- **§T01.2：正文与实现一致。** 生产回放调用 `pick_allocation`（`src/codist/arch_ratchet.py:248`）；W-13 直接断言 `allocation_valid` 有效为真、到期及撤销为假（`tests/test_m10_ratchet.py:117`、`tests/test_m10_ratchet.py:167`、`tests/test_m10_ratchet.py:178`）。

受理