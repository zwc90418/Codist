# C10-M7 · DRW-0021/T02 r5：修 r3 复审的 2 条 P1 与 1 条 P2

只改 `src/codist/submit.py`、`tests/test_worker_contract.py` 的 `Lifecycle`/`Submit` 与本任务夹具；不改图纸/ARCH/根账本，不写 Git。先读 `codex-review-r3.md`。

## P1-1 报告豁免必须有有效授权

- 新增 `_valid_waiver(waiver)`：`authorization` 必须匹配 `review_debt.WAIVER_AUTHORIZATION`（与 `review_debt.waiver_active` 同一格式），`expires_at` 必须是带时区 ISO-8601 且未过期。
- 报告 finding 的 `status=="waived"`、`finding` 自带的 `waiver`、以及债表行的 `waiver`，只有 `_valid_waiver` 通过才视为有效；缺 authorization、格式错误或过期 → 按未清处理（仍要求 P2 申请，P0/P1 仍阻塞）。
- 补测试：报告 P1 带未来 `expires_at` 但缺 `authorization` → 仍阻塞；补上合法 authorization → 放行；过期 → 不放行。

## P1-2 裁决必须绑定报告版本，路径要规范化

- `report_path` 统一用 `Path.resolve().relative_to(root.resolve()).as_posix()` 规范化；`reviews/./arch.json` 与 `reviews/arch.json` 得到同一 scope。
- `finding.adjudicated` 只在同时满足以下条件时关闭 `argued`：
  - `payload.review_id` 等于规范化 report path；
  - `event["at"] >= report["at"]`（裁决必须晚于它裁决的那份报告）；
  - verdict 在 `resolved/closed/accepted/dismissed`。
- 同一路径换新报告后，旧裁决因 `at` 早于新报告 `at` 而失效；补测试：旧报告裁决 → 新报告同 fid argued 仍拒；新报告后补裁决 → 放行；`reviews/./x` 别名与 `reviews/x` 判定一致。
- 如果 `report["at"]` 缺失/不可解析，按无法证明裁决范围处理（拒绝 `argued` 的放行）。

## P2-1 接收事件要保存督导最终选定的 rows

- `accept_p2` 追加 `note.closed` 时，把督导 rows 的稳定 JSON 放进 `payload.reason`（`json.dumps(rows, ensure_ascii=False, sort_keys=True, separators=(",", ":"))`）；`disposition` 仍为 `submit.p2_accepted`。
- 重试时：
  - 已有 `note.closed`：从 `payload.reason` 解析当初的 rows；与本次传入 rows 不一致 → `E_FIELD_OUT_OF_RANGE`；债表缺行/缺字段 → 按**当初 rows** 补写；一致则返回既有事件。
  - 没有 note：先写表再追加 note；若 note 追加失败，重试可从表行恢复。
- 补测试：接收 rows A → 删掉债表行 → 用 rows B 重试拒；用 rows A 重试恢复；两边齐全时重试不增事件。

## 验证

```
py -m unittest tests.test_worker_contract.Lifecycle
py -m unittest tests.test_worker_contract.Submit
py -m unittest tests.test_worker_contract.Lifecycle.test_c1   # … c7
py -m unittest tests.test_worker_contract.Submit.test_c1      # … c11
```

指定回归同 r1。不跑全量、不跑 `arch check`、不写 Git。

## 收据

在 `dispatch/DRW-0021/T02/receipt.md` 追加「r5」一节：授权校验、路径规范化与 at 绑定、rows 持久化的前后值、新增测试、re-red 证据。保留 r1–r4 历史。日志追加到 `run/`。

最后一行 `STATUS: done` 或 `STATUS: blocked`。
