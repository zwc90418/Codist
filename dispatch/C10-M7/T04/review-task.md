# C10-M7 · DRW-0020/T04 独立复审

T04 实现 REQ-148 / AC-173：`codist/worker-receipt@1` 字段闭集、config_digest 一致、逐字节可复现、无收据提交拒绝、时间只抄事件 at。请只读审查。

## 要读

- `drawings/DRW-0020.md` §3 T04、§4、§5.3
- `prd/PRD-0001.md` REQ-148 / AC-173
- `src/codist/worker_receipt.py`
- `tests/test_worker_contract.py` 的 `Receipt`
- `tests/fixtures/worker/receipt/`
- T04 `receipt.md`、`run/`

## 重点

1. 字段闭集是否严格；缺字段是否逐键列出；未知键是否拒。
2. `config` 是否与同一 `dispatch.requested.config_digest` 核对，不一致拒。
3. `serialize` 是否键排序、无墙钟、同输入逐字节相同；`at` 是否与事件封套 `at` 一致。
4. `require_receipt_for_submit` 是否真判“无收据/坏收据拒、合法放行”，不是 schema 空值替身。
5. review 三态、pending 首次提交边界；是否有未授权文件/改注册图纸账本/Git。

## 边界

只读；不跑套件；不改文件。`arch check` 红由 rev25 处理。结论 `dispatch/C10-M7/T04/codex-review.md`，最后 `REVIEW: pass|block`。
