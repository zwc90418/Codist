# DRW-0015 T06 收据 — claims init --write 增量合并

- 图纸：`DRW-0015` rev2（seq188）；任务 T06（build），AC-130 / REQ-106。
- 执行时间：2026-11-07；`py -3`；`$env:PYTHONPATH=F:\codist\src`。

## 1 逐条运行

| step | 命令 | 实际退出码 | 关键 stdout |
|---|---|---|---|
| C-01 | `py -3 -m codist.claims init --write` | **0** | `reqdiscuss/codist/claims.json：未改动（新增 0 条，保留 1217 条，共 1217 条）` |
| C-02 | `py -3 -m unittest tests.test_claims_init_merge` | **0** | `Ran 4 tests … OK` |
| C-03 | `py -3 -m unittest tests.test_claims_init_reset_gate` | **0** | `Ran 3 tests … OK` |
| C-04 | `py -3 -m unittest tests.test_claims_init_idempotent` | **0** | `Ran 3 tests … OK` |

## 2 真实 claims.json 零字节改动

- 运行前/后 sha256 均为
  `875a35f4569fa0e6b762758e4111e0c92cbe62457e6e6a873f71cba22214b457`。
- `git diff --exit-code -- reqdiscuss/codist/claims.json` 退出 **0**（无差异）。
- 合并按条款 id 增量为新 id 生成 `{verdict: undecided, digest, anchor}`；既有条目的
  `verdict` / `target` / `digest` / 其他顶层键原样保留；未在新文档出现的旧条款不删除。
- 无新增时**不写盘**；有新增时 `claims_store.save` 先写同目录 `.tmp` 再 `os.replace`，
  `os.replace` 失败会清理临时文件并保持原文件字节（`test_atomic_write_failure_keeps_original_bytes`）。
- `--reset` 现在以可选值形式要求操作员确认：`--reset` 无值退 2 且字节不变；
  `--reset <capability_ref>` 才重建。

## 3 改动文件

- 修改 `src/codist/claims.py`（`init_merge` / `--reset` 门）、`src/codist/claims_store.py`
  （`merge` / `rebuild` / 原子 `save`）。
- 新增 `tests/test_claims_init_merge.py`、`tests/test_claims_init_reset_gate.py`、
  `tests/test_claims_init_idempotent.py`。
