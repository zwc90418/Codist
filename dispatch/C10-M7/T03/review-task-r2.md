# C10-M7 · DRW-0020/T03 独立复审

T03 实现 REQ-146 / AC-171：三事件生命周期、`dispatch.once` runner 前写 started、单轮预算、历史两事件回放、直写 `Ledger.append` 门禁。请只读审查。

## 要读

- `drawings/DRW-0020.md` §3 T03、§4、§5.2 第 2/4 行
- `prd/PRD-0001.md` REQ-146 / AC-171
- `src/codist/worker_runtime.py` 的 `dispatch_events` / `round_budget`
- `src/codist/ledger_core.py`（事件闭集、能力表、迁移判定）
- `src/codist/ledger_shapes.py`（started/deferred/ended 形状）
- `src/codist/ledger_store.py`（`append` 直写门禁）
- `src/codist/dispatch.py`（`once` 三事件接线与超时）
- `tests/test_worker_contract.py` 的 `Events`/`Budget`
- `tests/test_dispatch_events.py` 的迁移断言
- T03 `receipt.md`、`blocked.md`、`run/06-r2-*.out`

## 重点

1. `dispatch.started` / `deferred` 是否进闭集、能力表只 supervisor；payload 形状是否严格；`ended` 缺 started 是否在 `Ledger.append` 直写入口就被拒（不是只 service 层），且不写行/HEAD。
2. `once` 是否 runner 前写 started、runner 后写 ended；超时是否 `outcome=timeout` 并耗尽该轮；是否读墙钟（应只用事件 at）。
3. 单轮预算是否只 `started.at → ended.at`，排队/探针不计入，三轮独立；历史两事件是否只读回放、不补 started/不重算。
4. `deferred` 是否不写 started/ended、不计 attempts；探针全失败路径留给 DRW-0021 是否被冒充。
5. 旧测试迁移是否把“缺 started 的 ended”断言删掉/降级；同 id 运行中冲突是否真有断言。
6. 是否有未授权文件、改注册图纸/账本/Git。

## 边界

只读；不跑套件；不改文件。`arch check` 因 worker_runtime 新模块未登记而红，由督导 rev25 处理。结论落 `dispatch/C10-M7/T03/codex-review-r2.md`，最后 `REVIEW: pass|block`。
