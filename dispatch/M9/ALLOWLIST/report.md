STATUS: done

# M9-ALLOWLIST 报告：把 `tests/test_supervisor_loop.py` 登记进 `current.jsonl` 直读白名单

## 1. 结论

已将 `tests/test_supervisor_loop.py` 按字母序登记进 `tests/test_plan_segments.py` 的 `DIRECT_ACCESS_ALLOWLIST` 并附理由注释。两项验收命令均 `exit=0`，原始输出已落盘至 `dispatch/M9/ALLOWLIST/run/01-plan-segments.out`。

## 2. 改动明细

- **修改文件**：`tests/test_plan_segments.py`（仅此 1 个测试文件，新增 2 行，未改其他行）
- **改动位置**：`DIRECT_ACCESS_ALLOWLIST`（`L43-L44`，位于 `"tests/test_prd_register.py"` 与 `"tests/test_watermark.py"` 之间）
- **新增内容**：
  ```python
      # T02 用临时根的空 current.jsonl 证明「空转 tick 零账本写入」，不触碰仓库账本。
      "tests/test_supervisor_loop.py",
  ```
- **未改动部分**：
  - `DISPLAY_REFERENCES` 整行白名单口径原样保留，未作任何修改；
  - `test_current_segment_references_have_explicit_repository_allowlist` 的扫描范围与断言原样保留，未缩小扫描范围或放宽断言。

## 3. 验收结果

证据文件：`dispatch/M9/ALLOWLIST/run/01-plan-segments.out`

| # | 命令 | 结果 | 退出码 |
|---|---|---|---:|
| 1 | `py -X utf8 -m unittest tests.test_plan_segments` | `Ran 11 tests in 2.069s` — `OK` | `0` |
| 2 | `py -X utf8 -m unittest tests.test_supervisor_loop` | `Ran 4 tests in 1.589s` — `OK` | `0` |

## 4. 纪律核对

- 写范围：仅修改 `tests/test_plan_segments.py`，并写入验收输出 `dispatch/M9/ALLOWLIST/run/01-plan-segments.out` 与本报告 `dispatch/M9/ALLOWLIST/report.md`。
- 未触碰 `src/**`，未跑全量测试套件，未执行 Git 写操作，未写账本。
