# C10-M7 · DRW-0020/T02 独立复审

## 背景

T02 实现 REQ-141 / AC-166；r1 因旧 CLI 成功断言与“operator 直接发起被拒”冲突阻塞，r2 已把旧断言迁到新契约。请只读审查实现与测试，不跑套件。

## 要读

- `drawings/DRW-0020.md` §3 T02、§4、§5.2 第 3 行
- `prd/PRD-0001.md` REQ-141 / AC-166
- `src/codist/worker_runtime.py`
- `src/codist/dispatch.py` 的 `parse_spec`、`requested_payload`、`request`、`once`
- `tests/test_worker_contract.py` 的 `Stage`
- `tests/test_dispatch_events.py` 的 `DispatchCliTest`
- `tests/fixtures/worker/dispatch/`
- `dispatch/C10-M7/T02/receipt.md`、`blocked.md`、`run/08-r2-*.out`

## 重点

1. 三轴是否独立、stage 是否只来自工具/必填参数；不符时是否在 runner/started 前拒绝，账本无 started、无预算消耗。
2. 缺 stage / 两制品 / operator 直接发起的拒绝码与 `capability.denied` 证据；CLI 与可信 API 的边界是否清楚。
3. `parse_spec` 三轴是否原样进 `dispatch.requested`；旧 spec 是否仍兼容；T01 的 `fields` 白名单是否未被绕过。
4. `Stage` 是否真测拒绝面，CLI 测试迁移是否没有删掉成功路径覆盖（可信 `dispatch.once` 里仍有 recorded/duplicate/error）。
5. 是否有未授权文件、改注册图纸/账本/Git、或把 stage 权威交回 worker。

## 边界

只读；不跑套件；不改文件。`arch check` 因 worker_runtime 新模块未登记而红，由督导后续 rev25 处理，不在本次 T02 范围。结论落 `dispatch/C10-M7/T02/codex-review-r2.md`，最后 `REVIEW: pass|block`。
