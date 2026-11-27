# C10-M7 · DRW-0021/T01 独立复审

T01 实现 REQ-145 / AC-170：按 worker_type 的通道组、优先级串行探针、第一个通过即用、全失败 deferred（无 started/ended/预算）、`dispatch.once` 接线、`review_channel` 复用同一 `probe_serial`。r2 还按督导裁定修了 requested/started 配置摘要接缝（收据绑 started 实际组，不绑探针前 requested 摘要）。

## 要读

- `drawings/DRW-0021.md` §3、§4 T01、§5
- PRD REQ-145 / AC-170
- `src/codist/channel_probe.py`
- `src/codist/dispatch.py` 的 `once` 探针接线
- `src/codist/review_channel.py`
- `src/codist/worker_receipt.py` 的 `check_receipt`/`require_receipt_for_submit`
- `tests/test_worker_contract.py` 的 `Channels`、`Receipt` 相关调整
- `tests/fixtures/worker/channels/`
- T01/T04 receipt、run

## 重点

1. 组四项齐全、可继承全局默认、`group_id/config_digest` 由工具算；worker 不能选组/改配置。
2. 串行探针按优先级，第一通过即用；前两组失败第三组成功用第三组；全失败只写 deferred（无 started/ended、不计预算/attempts），tried_groups/reason 齐全。
3. `started` 带实际组 id/effort/config_digest/prompt_sha256；与优先级不符拒；`review_channel` 与 worker 共用同一函数，不复制算法。
4. r2 接缝：requested 配置集摘要 vs started 实际组；收据绑 started 时放行合法、组不同拒；legacy 无 started 的 requested 摘要负例保留。T04 原有字段闭集/序列化/at/not_applicable 未回退。
5. 未授权文件/改注册图纸账本/Git。

边界：只读、不跑套件、不改文件；`arch check` 红由最终 rev 处理。结论 `dispatch/DRW-0021/T01/codex-review-r2.md`，最后 `REVIEW: pass|block`。
