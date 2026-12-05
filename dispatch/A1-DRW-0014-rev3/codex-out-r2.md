**`STATUS: blocked`。** 两条真实根 `plan --check` 都退出 `2`，且逐字节验证只有批准的两行差异。唯一待裁决的是 `drawing@7` 的表达冲突：两步保留指定的直接命令和 `intent: red` 后，校验器各报一条 `E_STEP_RED_NOT_TEST`。评审落盘也不会消除这两条拒绝。

- `run_steps.py` 退出 `1`：51 步中 50 步符合判据。`T08-C-11` 如实记录 `pending: review-not-landed` 和 `ok: false`；pending 不豁免结构拒绝。
- `drawing check --stage list` 退出 `2`：两条 `E_STEP_RED_NOT_TEST`，一条 `E_PLACEHOLDER_MISSING`。35 条 wiring 负例及两组定向测试（38 项、13 项）均退出 `0`。
- 签字工具已更新，并验证当前证据会被拒签。未签字、未注册、未发起评审。新 `drawing_hash` 为 `04f00a9f…`，未签 Markdown SHA-256 为 `62906e0f…`，完整哈希与基线见 `dispatch/A1-DRW-0014-rev3/report.md:1`。

下一步请裁决：为顺序型红灯定义明确的校验契约，或改用 `@7` 接受的测试步骤，并另存真实根命令证据。两种方案见 `dispatch/A1-DRW-0014-rev3/blocked.md:1`。