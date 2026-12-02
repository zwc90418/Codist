已起草 `drawings/DRW-0056.candidate.md:1`，三项任务覆盖全部 12 条 PRD 验收用例；命令已逐字核对，未运行尚待实现的测试。回执见 `dispatch/M10/drw0056-draft-report.md:1`。

- **ARCH 检查：exit 0。** 实测 `review.py` 2090 行、`review_channel.py` 1402 行，均与棘轮锚点一致；新模块硬顶为 400 行。
- **图纸只读检查：exit 2。** 仅余两项前置：M10A 尚未收口，DRW-0056 rev1 缺评审记录或占位。默认 `drawing check` 成功会注册并写账本，因此未运行。
- T02 保留 feature 职责，机器字段用当前 schema 支持的 `build`。退役计划见 `drawings/DRW-0056.candidate.md:23`。

仅新增候选和回执；未改实现、测试、账本、注册表或已注册图纸。下一步由督导确认 M10A 收口、取得候选评审记录，再复跑门禁并注册。