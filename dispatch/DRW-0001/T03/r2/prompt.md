# T03 派工提示（r2，白名单登记后收口）

你在 r1 完成 `tests/test_ledger_e2e.py`，但全量被 T04 的
`tests/test_plan_segments.py::test_current_segment_references_have_explicit_repository_allowlist`
挡住：新测试为验证切段/事件不丢而直接读 `current.jsonl`，未登记在
`DIRECT_ACCESS_ALLOWLIST`。

## 裁定

T04 D-03 的原话是“除 `ledger_store` 外不得出现直读 `current.jsonl` 的代码（**夹具与测试名录白名单**）”。
`tests/test_ledger_e2e.py` 是 T03 的合法测试，**授权把它加入白名单**：

- 只改 `tests/test_plan_segments.py` 的 `DIRECT_ACCESS_ALLOWLIST`，加一行 `"tests/test_ledger_e2e.py",`；
- 不改产品代码、不改 T04 的判定逻辑、不放宽为 glob/前缀；
- 这是 T03 收口的测试登记，不是新能力；在回执里写清。

## 继续

- 用 r1 已写好的 `tests/test_ledger_e2e.py`（不要重写；如需小修只动该文件）。
- 重新跑：
  - `python -m unittest tests.test_ledger_e2e`（0）
  - `python -m unittest tests.test_plan_segments`（0）
  - `python -m unittest discover -s tests -t .`（0，400 条左右）
  - C-01..C-13 全部按 r1 合同再跑一次，记录真实退出码
- C-12 前后账本事件数应不变（38 → 38）；C-04 不应改动 `docs/PROGRESS.md`。
- 清理 `.lock`/临时文件；不跑 git、不联网、不碰真实 DSH。

## 回执

格式同 r1；必须给结论（completed）、步骤表、X-01..X-07、改动清单（应只有
`tests/test_ledger_e2e.py` 新增 + `tests/test_plan_segments.py` 一行白名单）、测试条数、风险。
最后一行 `T03 r2 回执结束。`
