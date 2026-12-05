# DRW-0015 T07 收据 — impact prd-candidates 差异与 scope 映射

- 图纸：`DRW-0015` rev2（seq188）；任务 T07（build），AC-131 / REQ-107。
- 执行时间：2026-11-07；`py -3`；`$env:PYTHONPATH=F:\codist\src`。

## 1 逐条运行

| step | 命令 | 实际退出码 | 关键 stdout |
|---|---|---|---|
| C-01 | `py -3 -m codist.impact prd-candidates prd/PRD-0001.md` | **0** | `PRD 候选集：requirements=0 acceptance=0` / `两版 PRD 的 REQ/AC 无变化`（rev21→rev22 零内容改动） |
| C-02 | `py -3 -m unittest tests.test_impact_prd_candidates` | **0** | `Ran 9 tests … OK` |
| C-03 | `py -3 -m unittest tests.test_impact_prd_no_mapping` | **0** | `Ran 3 tests … OK` |
| C-04 | `py -3 -m unittest tests.test_impact_prd_readonly` | **0** | `Ran 1 test … OK` |
| C-05 | `py -3 -m unittest tests.test_impact_affected_lower_bound` | **0** | `Ran 8 tests … OK` |
| C-06 | `py -3 -m codist.impact check` | **0** | `记录可用：arch/impacts/PRD-0001.rev22__ARCH-0001.rev8.json（等级 none）` |

## 2 候选集与下限

- `impact_prd.diff_blocks` 对 REQ/AC 按 id 输出 added/removed/changed，changed 带
  `fields`；列表与 changed 均排序，同一输入两次逐字相同。
- 映射只读 `drawings/REGISTRY.json` 里最新 revision 的已注册图纸；正文
  revision/drawing_hash 与 registry 不一致时记 `E_IMPACT_PRD_DRAWING` 并退 2，
  不再静默跳过导致候选下限变空。`tests/test_impact_affected_lower_bound.py`
  的 `test_drawing_drift_fails_closed` 同时覆盖 `impact check` 与 `prd-candidates`。
- 上一版 PRD 只从 registry 选，并核对产物 `prd_hash` / `prd_digest` 与 registry；
  漂移记 `E_IMPACT_PRD_ARTIFACT` 并退 2（`test_prd_history_drift_fails_closed`）。
- 组件映射从最新已注册 ARCH 的 rev 快照/正文读取并核对 `arch_hash`；候选模块
  缺 component 记 `E_IMPACT_PRD_COMPONENT` 并退 2（`test_arch_component_drift_fails_closed`）。
- 无图纸命中时输出显式 `无图纸可映射`（`tests/test_impact_prd_no_mapping.py`）。
- 坏夹具 `tests/fixtures/impact/lower-bound-bad/`：PRD rev1→rev2、图纸 scope 命中
  `REQ-01`/`AC-02`，候选 `components=[c1] / modules=[m2] / drawings=[DRW-0001]`，
  记录 affected 为空 → `E_IMPACT_PRD_FLOOR` 退 2；补全或加宽后同一夹具退 0。
- `impact check` 把候选下限作为额外 findings 消费；真实仓库零变更时下限为空，
  仍退 0。

## 3 改动文件

- 新增 `src/codist/impact_prd.py`、`tests/test_impact_prd_candidates.py`、
  `tests/test_impact_prd_no_mapping.py`、`tests/test_impact_prd_readonly.py`、
  `tests/test_impact_affected_lower_bound.py`、`tests/fixtures/impact/lower-bound-bad/`。
- 修改 `src/codist/impact.py`（`prd_candidates` / `check` 符号、`prd-candidates` 子命令、
  下限消费）；`drawing_registry.py` 仅作为只读索引被消费，未改文件。
