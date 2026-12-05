**DRW-0021/T01 独立复审阻塞。** r2 的收据接缝符合督导裁定，`dispatch.once` 的两条运行路径和一个图纸拒绝码仍需修正。

- **P1｜有配置时，默认探针恒失败。** 已配置通道组的 `once` 调用只要未显式传入 `probe`，每组都会返回 `transport_unavailable`。即使第三组可用，也会记为 `deferred`。c1 显式注入了探针，覆盖不到这条路径。应接入工具持有的传输适配器，并从默认入口验证第三组成功。[派工入口](F:/codist/src/codist/dispatch.py:629) · [默认探针](F:/codist/src/codist/channel_probe.py:112) · [c1 夹具](F:/codist/tests/test_worker_contract.py:1733)
- **P1｜缺配置时，带 `worker_type` 的派工跳过探针。** 类型配置和全局默认都缺失时，`load_worker_plan` 返回 `None`。`once` 随后直接写 `started` 并运行 spec 指定的 runner，事件缺少实际 `group_id` 和 `config_digest`。应将这类请求作为配置错误拒绝，把旧行为限定于无 `worker_type` 的历史调用。[配置加载](F:/codist/src/codist/channel_probe.py:61) · [启动分支](F:/codist/src/codist/dispatch.py:620)
- **P2｜c3 锁定了错误的拒绝码。** 错序选择确实被拒，但图纸 W-01 指定 `E_FIELD_OUT_OF_RANGE`，实现和测试却使用 `E_CHANNEL_PRIORITY`。因此 c3 的退出码为 0 仍不能验收这条接线。应按已注册图纸对齐实现和断言。[图纸判据](F:/codist/drawings/DRW-0021.md:515) · [实现](F:/codist/src/codist/channel_probe.py:58) · [c3 断言](F:/codist/tests/test_worker_contract.py:1806)

已核对 worker 与 reviewer 共用 `probe_serial`。收据按 `started` 实际组放行或拒绝，legacy 路径保留 `requested` 摘要校验。已有日志记录 `Channels` 6 项、`Receipt` 12 项、指定回归 227 项通过。[收据校验](F:/codist/src/codist/worker_receipt.py:164) · [评审探针](F:/codist/src/codist/review_channel.py:1040) · [回归记录](F:/codist/dispatch/DRW-0021/T01/run/drw-0021-r2-config-seam-regression.out:317)

本轮只读核验，未运行套件或写 Git。注册目录未见差异，共享工作区的其他改动无法仅凭当前状态归因。按只读边界，结论在此返回，`dispatch/DRW-0021/T01/codex-review-r2.md` 未落盘。

REVIEW: block