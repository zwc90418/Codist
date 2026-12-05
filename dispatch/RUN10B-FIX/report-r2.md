STATUS: done

- P2-1：`skills/codist-drawing/SKILL.md:105` 区分非真测试或未点名断言的 `E_STEP_RED_NOT_TEST`，与红灯 `expect_exit=0` 的 `E_STEP_INTENT`（另报 `E_RED_EXPECT_ZERO`）。
- P2-2：`skills/codist-drawing/SKILL.md:108` 明确 `produces[].step` 填生产步的 `run.id`，区分步骤消费的严格先后和显式交付物级消费的有效生产步证据。
- `tests/test_skills_inventory.py:126` 的 C11 只追加四个教学词项，不改断言或 C12；未改 review 片。
- `run/` 下 07、08、09 均退出 `0`：inventory 65 项通过，doctor 核对 32 条 CLI 引用，drawing `165/200` 行且 `_contract_offenders=[]`。命令与证据详见 `receipt-r2.md`。
- 未写 Git、未跑 RUN10B 或其他实验、未发起评审；等待复审。
