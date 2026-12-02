P0: 0
P1: 0
P2: 1

## 五问裁定
1. **缺失已修；不可读未必点名。** 治理内 `modified` 文件缺失时，`write-set-margin` 返回 `ok=False`、`E_FIELD_OUT_OF_RANGE`，且 `detail` 包含声明路径。文件存在但无法按 UTF-8 解码时也会拒绝，错误码相同，但 `detail` 不含路径。
2. **`created` 未受影响。** `src/codist/doctor.py:257` 只对缺失的治理内 `modified` 抛错；缺失的 `created` 仍按 0 行计算。新增用例第二次预检时，该 `created` 文件仍不存在，断言整轮通过。
3. **治理范围未变。** `src/codist/doctor.py:261` 对测试文件记录实测行数后直接 `continue`，不计算余量。`tests/test_m10_preflight.py:324` 仍用同一个 500 行测试文件验证：源文件 401 行时拒绝，400 行时通过。
4. **用例有效，未弱化旧断言。** `tests/test_m10_preflight_margin.py:17` 在注册图纸前将目标改声明为 `modified`，不创建文件；首次预检断言唯一失败项、错误码、路径和修复提示。随后只补回该文件并断言整轮通过。原测试文件的 SHA-256 与 T04 绑定一致。
5. **未见旁改。** 对比 T04、T05 的 `doctor.py` 补丁，增量仅涉及保留声明类别、处理缺失的 `modified` 及选择对应修复提示。其余七项判据、文案和返回结构未变。三项候选绑定均已核对；本次未运行测试、未改文件、未写 Git。

## Findings
- [P2] `src/codist/doctor.py:255` — 不可读时没有保证 `detail` 点名路径。`src/codist/ratchet_inputs.py:13` 直接按 UTF-8 解码；遇到非法字节，`UnicodeDecodeError` 只报告编码、字节和位置。`src/codist/doctor.py:289` 将异常转成失败项时未补入路径。不影响拒绝，但不满足 rev8 的“不可读即失败并点名”。应在读取治理内 `modified` 文件的边界补入声明路径，并用非法 UTF-8 文件断言错误码和路径。

## 结论
fail