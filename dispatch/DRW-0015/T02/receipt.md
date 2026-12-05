# DRW-0015 T02 收据 — next --preflight 阶段缺口预检

- 图纸：`DRW-0015` rev2（seq188）；任务 T02（build），AC-126 / REQ-102。
- 执行时间：2026-11-07；`py -3`；`$env:PYTHONPATH=F:\codist\src`。
- 原始命令与退出码：`dispatch/M5/D2/logs/tasks-final.log` 的 T02 段。

## 1 逐条运行

| step | 命令 | 实际退出码 | 关键 stdout |
|---|---|---|---|
| C-01 | `py -3 -m codist next --preflight --json` | **0** | 确定性 JSON：`stage=dispatch`、`action`、`skill`、`missing=[]`、`blocked_by` 非空 |
| C-02 | `py -3 -m unittest tests.test_next_model_preflight` | **0** | `Ran 7 tests … OK` |
| C-03 | `py -3 -m unittest tests.test_next_model_preflight_readonly` | **0** | `Ran 2 tests … OK` |

## 2 内容与只读证据

- 五类缺口（`review_record` / `placeholder` / `dry_run` / `upstream_pin` / `impact_record`）
  一次列全；`missing` 按 `(kind, object, reason)` 排序；同一事实两次 JSON 逐字相同。
- `tests/test_next_model_preflight_readonly.py` 在真实仓库运行前后对 `ledger/` 全目录、
  `prd/REGISTRY.json`、`drawings/REGISTRY.json` 与根目录清单做哈希/清单比较，均不变。
- 候选制品未注册时也会按正文 id/revision 查评审记录/占位：已有 PRD 文档但缺评审时
  不会漏报（`tests/test_next_model_preflight.py` 的 `test_unregistered_prd_document_still_reports_review_gap`）。

## 3 改动文件

- 新增 `src/codist/next_model.py`（T02 纯函数）、`tests/test_next_model_preflight.py`、
  `tests/test_next_model_preflight_readonly.py`。
- `src/codist/next.py` 的 `--preflight` 分支懒加载 `next_model`；默认路径不依赖它。
