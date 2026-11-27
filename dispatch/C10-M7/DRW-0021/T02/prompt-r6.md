# C10-M7 · DRW-0021/T02 r6：修 r4 复审的 3 条 P1 与 1 条 P2

只改 `src/codist/submit.py`、`src/codist/ledger_shapes.py`（只加一个可选字段）、`tests/test_worker_contract.py` 的 `Lifecycle`/`Submit` 与本任务夹具；不改图纸/ARCH/根账本，不写 Git。先读 `codex-review-r4.md`。

## P1-1 裁决必须绑报告内容（同路径、同 at 换内容也要重裁）

- `ledger_shapes.py` 的 `finding.adjudicated` 增加**可选** `report_sha256`（str）；不改必填面、不改能力表。
- `submit.py` 计算当前报告原始字节的 `report_sha256`，裁决事件只有在：
  - `payload.review_id` 属于当前报告 scope（路径、文件名、stem 三种写法都接受，见 P1-2）；
  - `payload.report_sha256 == 当前 report_sha256`（缺失即不认，不再用 `at` 兜底）；
  - verdict 在 `resolved/closed/accepted/dismissed`；
  才可关闭 `argued`。
- 补测试：同路径、同 `fid`、保留原 `at`、只改 finding 内容并重绑收据 → 旧裁决失效；补一条带新 `report_sha256` 的裁决 → 放行。

## P1-2 正式 argue 入口的争议也要被提交门看见

- scope 接受三种 review_id 写法：`reviews/x.json`、`x.json`、`x`（`review.py` 的 CLI 用单个文件名）。
- 对当前报告内的每条 finding：若存在同 scope、同 `fid` 的 `finding.disputed`，且没有更晚的、`report_sha256` 匹配当前报告的 `finding.adjudicated` 关闭它 → `E_SUBMIT_DISPUTED`（P3 也不例外）。
- 补测试：用正式 `review.argue` 等价的事件（review_id 为文件名）写一条 P3 争议 → 提交门 `E_SUBMIT_DISPUTED`；补裁决后放行。

## P1-3 `note.closed` 不得因 rows 超 4 KiB

- `accept_p2` 的 `payload.reason` 只存短承诺：
  `{"rows_sha256": content_hash(rows), "path": "reviews/P2-DEBT.json"}`（`json.dumps` 稳定、紧凑）。
- 不再把 rows 全文塞进事件。补测试：多行/长 summary 的合法接收，完整事件 `json.dumps(event, ensure_ascii=False).encode()` 不超过 4096 字节，账本写入成功。
- 超限时不得先改债表或追加事件。

## P2-1 债表 owner/due 被改后直接提交也要拒

- `submit_gate` 对每条必交 P2：
  - 债表行必须存在且 id/artifact/summary 匹配；
  - 取这些行的 canonical `rows_sha256`，必须等于接收事件 `payload.reason.rows_sha256`；不等 → `E_SUBMIT_OPEN_FINDING`。
- 这同时覆盖 `accept_p2` 重试：缺行/改值都不能恢复。
- 补测试：接收 rows A 后把表中 owner/due 改成 B，直接 `submit_gate` 拒；改回 A 通过。

## 验证

```
py -m unittest tests.test_worker_contract.Lifecycle
py -m unittest tests.test_worker_contract.Submit
py -m unittest tests.test_worker_contract.Lifecycle.test_c1   # … c7
py -m unittest tests.test_worker_contract.Submit.test_c1      # … c11
```

指定回归同 r1。不跑全量、不跑 `arch check`、不写 Git。

## 收据

在 `dispatch/DRW-0021/T02/receipt.md` 追加「r6」一节：report_sha256 绑定、scope 三写法、dispute 覆盖、rows 承诺与 4 KiB 边界、新增测试、re-red 证据。保留 r1–r5 历史。日志追加到 `run/`。

最后一行 `STATUS: done` 或 `STATUS: blocked`。
