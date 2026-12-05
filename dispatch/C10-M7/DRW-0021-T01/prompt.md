# C10-M7 · DRW-0021/T01：通道组与串行探针（REQ-145 / AC-170）

## 定位

DRW-0021 第一轮。实现按 `worker_type` 的通道组 `{vendor,model,effort,channel}`（可继承全局默认）、优先级串行探针、第一个通过即用、全失败只写 `dispatch.deferred`（无 started/ended、不计预算）；`dispatch.once` 在 requested 后、started 前调用探针；`review_channel` 复用同一 `probe_serial`，不复制优先级算法。

读 `drawings/DRW-0021.md` §4 T01、§5、§3；PRD REQ-145 / AC-170；T01-T06 已落地的 `worker_config`/`worker_receipt`/`worker_runtime`/`dispatch`。

## 允许改

- `src/codist/channel_probe.py`（新建）
- `src/codist/dispatch.py`（`once` 探针接线；started 带实际组/config_digest/prompt_sha256；全失败写 deferred）
- `src/codist/review_channel.py`（调用 `probe_serial` 的适配，不复制算法）
- `tests/test_worker_contract.py`（只追加 `Channels` 类；不改已有类）
- `tests/fixtures/worker/channels/`（新建：组配置、优先级、全失败）
- `dispatch/C10-M7/DRW-0021-T01/` 或 `dispatch/DRW-0021/T01/`（prompt/receipt/run/blocked）

禁止：改 `drawings/`、`prd/`、`arch/`、`ledger/`、`reviews/`、`docs/`；写 Git；注册；全量；`arch check`。

## 顺序

1. C-01 `python -m unittest tests.test_worker_contract.Channels` 预期 1（red）。
2. 实现 `channel_probe` + dispatch/review_channel 接线。
3. `Channels` → 0；AC-170/c1..c4 逐条 → 0。
4. 回归 Types/PromptDocs/Stage/Events/Budget/Receipt/Authority/SelfReview/Docs + `tests.test_dispatch_events` + `tests.test_skills_inventory` + `tests.test_m6_review` → 0。
5. 不跑全量/`arch check`。

## 口径

- 组来自 `worker/<type>` 配置（可继承全局默认）；组必须四项齐全；`group_id`/`config_digest` 由工具算，worker 不能选组/改配置。
- 串行探针按优先级，第一个通过返回；前两组失败第三组成功要用第三组并记录组 id。
- 全失败只写 `dispatch.deferred{dispatch_id,worker_type,artifact_kind,stage,tried_groups,reason}`；无 started/ended，不计 attempts/预算。
- `started` 带实际组 id、`runner.effort`、`config_digest`、`prompt_sha256`；与配置优先级不符拒。
- `review_channel` 与 worker 共用 `probe_serial`（同一函数、两组配置），不复制优先级算法；测试接缝证明同配置同 group_id。
- worker 请求改通道被拒并写 `capability.denied`。

## 收据

`dispatch/DRW-0021/T01/receipt.md`：命令/退出码；实际组 id/config_digest；deferred try 列表；red 失败原文；`channel_probe.py` sha256；未证明项。

不写 Git/注册/碰图纸账本；blocked 写清。末尾 `STATUS: done|blocked`。
