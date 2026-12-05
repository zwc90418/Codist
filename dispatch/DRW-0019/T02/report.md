STATUS: done

# DRW-0019 / T02 报告：reviewer 通道（AC-27 / AC-28）

## 结论

T02（REQ-19，AC-27 / AC-28）已交付。`src/codist/review_channel.py` 提供 T07 合同
要求的 `probe` / `reuse` / `backoff` 三个接口；1–5 组串行探针、首个成功即用、
全失败落 `review.failed` 记录且不放行、15 分钟/1 小时/3 小时三段退避、未到点
重复发起被拒、代码评审复用同一配置与探针摘要、报告记录实际组与提示词哈希，
均有真 CLI 与类测试证据。自评审 r1–r6 六轮后 **r6 pass（P0 0 / P1 0 / P2 0 / P3 0）**。

## 交付

| 交付 | 路径 |
|---|---|
| D-01 通道实现 | `src/codist/review_channel.py` |
| D-02 通道测试（28 tests） | `tests/test_review_channel.py` |
| D-03 夹具 | `tests/fixtures/review-channel/` |
| D-05 red 探针 | `tests/review_channel/{probe,reuse,backoff}.py` |
| D-04 收据 | `dispatch/DRW-0019/T02/receipt.md` |

## 证据表

| 编号 | 命令 | exit | 结果 |
|---|---|---|---|
| 01 / C-02·C-04·C-06 | `py -m unittest tests.test_review_channel -v` | 0 | **Ran 28 tests / OK** |
| 02 / C-01 | `py -m unittest tests.review_channel.probe.Probe.test_c1_group_bounds` | **1** | red 收据：`test_c1_group_bounds … 尚未实现，AC-27/c1` |
| 03 / C-03 | `py -m unittest tests.review_channel.reuse.Probe.test_c1_reuse_digest` | **1** | red 收据：`test_c1_reuse_digest … AC-28/c3` |
| 04 / C-05 | `py -m unittest tests.review_channel.backoff.Probe.test_c1_retry_after` | **1** | red 收据：`test_c1_retry_after … AC-28/c1` |
| 05 / EP-03·C-07 | `py -m codist.review run --type drawing --artifact tests/fixtures/review-channel/drawing.md --root tests/fixtures/review-channel/ok` | 0 | 报告 `reviews/drawing.6b23bd2f4323.report.md` |
| 06 / W-03 | `… --root tests/fixtures/review-channel/six-groups` | **2** | `E_FIELD_OUT_OF_RANGE` |
| 07 / W-04 | `… --root tests/fixtures/review-channel/config-type` | **2** | `E_TYPE_MISMATCH` |
| 08 / EP-04·C-08 | `py -m codist.review tick --root tests/fixtures/review-channel/retry-due` | 0 | `due=1 landed=1 ledger=present` |
| 09 / W-05 | `py -m codist.review tick --root tests/fixtures/review-channel/retry-missing` | **2** | `E_FIELD_MISSING` |
| 10 | `py -m unittest discover -s tests -t .` | 0 | **Ran 2777 tests in 337.897s / OK** |

证据文件：`dispatch/DRW-0019/T02/run/01…10-*.out`；哈希：`run/gates.log`。

## AC 对照

- **AC-27/c1**：0 组与 6 组在探针前被拒（`E_FIELD_OUT_OF_RANGE`），不写失败记录。
- **AC-27/c2**：探针失败不发起评审（`review run` 退 2，无报告、无 `review.requested`）。
- **AC-27/c3**：全失败落 `reviews/*.review.failed.json`（`released=false`）且不放行；
  缺时钟时拒绝且不写 `at=""` 的不可读记录。
- **AC-27/c4**：报告 `channel.probe.actual_group.name = "c1"`；`attempts` 只到 c1（首个
  成功即停）；`prompt_sha256 = 10f066a9…`；c2 未探。
- **AC-28/c1**：`RETRY_AFTER = (900, 3600, 10800)`；attempt 1/2/3 分别 15m/1h/3h，
  attempt 4 用尽；EP-04 `tick` 按到期记录重试。
- **AC-28/c2**：未到点 `probe` 返回 `E_FIELD_OUT_OF_RANGE`，`tick` 不发起、不追加。
- **AC-28/c3**：`reuse(type="code")` 与 `reuse(type="drawing")` 的
  `config_sha256` / `probe_sha256` / `prompt_sha256` 完全相同；声明漂移即拒
  （`E_FIELD_OUT_OF_RANGE`），缺声明即拒（`E_FIELD_MISSING`）。
- **AC-28/c4**：`review run` 先 probe 后 reuse；全失败无报告，成功报告含 probe 证据。

## 全量与评审计数

- 全量：`Ran 2777 tests in 337.897s`，`OK`（派工基线 2749 + 本任务 28）。
- 自评审：r1 0/1/3 → r2 0/1/2 → r3 0/1/3 → r4 0/1/1 → r5 0/1/1 → **r6 0/0/0 pass**。
  评审产物：`codex-r1.md` … `codex-r6.md`；任务书 `review-task-r1.md` … `r6.md`。

## 已知边界

1. **`review.failed` 尚非账本事件**：`ledger_core.EVENT_TYPES` / `ledger_shapes`
   未登记，`Ledger.append` 会拒绝。T02 按 M6 §4.3 形状落
   `reviews/<stem>.<key>.a<attempt>.review.failed.json` + `ok=false`；事件登记见
   `propose.md` 第一项 `propose(repair)`。
2. **并发 tick 原子去重属 T07**：`backoff` 提供 attempt/config 级幂等 id，串行重复
   tick 不追加；并发“查—写”在 `review.py:command_tick`，T02 不改 `review.py`。
   第二项 `propose(repair)` 请 T07 在 `ledger.locked()` 内查重后追加。
3. **真实通道传输**：M6 离线；默认 `TRANSPORT` 只认夹具声明，未配置即
   `transport_unavailable` 全失败不放行；M7/M8 替换该接缝。
4. **`probe` 时钟**：T07 合同无 `at` 形参，时点只来自 `<root>/review-clock.json`；
   缺时钟时全失败拒绝且不写记录。
5. **W-04 夹具分支**：`config-type` 用 `priority` 字符串（wiring 的“或”分支），
   严格校验对 `channels` 对象与 `priority` 字符串都报 `E_TYPE_MISMATCH`。

## 未碰 / 未 Git

未修改 `src/codist/review.py`、`prd/`、`arch/`、`drawings/`、`ledger/`（真实账本）、
`reviews/`（真实仓库）、`skills/`；未执行 Git；未对真实仓库根跑
`codist.closure check`。收据见 `dispatch/DRW-0019/T02/receipt.md`。
