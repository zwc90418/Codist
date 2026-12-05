**`propose(repair)`，不申请验收。** 回执见 `dispatch/DRW-0049/T02/report-r2.md:1`。

- 已将纯解析下沉到 `arch_review` 并接入 CLI；精确 JSON 断言和历史伪造夹具均已通过。
- 实仓 8 笔带 `limit` 的分配全是 400，等于当前生效值；用临时配置显式启用合法下界 408 后，8 笔也全部回放通过。
- 其余指定证据通过；追加等值用例仍红。`tests.test_agents_config` 的两条失败在改动前后均复现，属既存。未写实仓账本或 Git。

**请确认写集**：允许 `arch_headroom.py` 做薄委派，并允许 `arch_ratchet.py`、`ratchet_inputs.py` 提取共享的注册基线核验入口。这样追加门才能取得与 CLI 一致的下界，不复制判据，也不引入 `io → service` 环。