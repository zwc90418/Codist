<!-- preflight: task=DRW-0027/T03 drawing=DRW-0027 stage=build write=src/codist/drawing_relations.py,tests/test_dry_run_timestamp_gate.py,tests/change_support.py -->

# DRW-0027 T03：首次注册干跑的 `at` 不得晚于注册时刻（REQ-171 / AC-197 c2 的真实缺口）

你是 codist 仓库（`F:\codist`）的施工 worker。**合同在图纸里**：

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 dispatch/M9/task_spec.py drawings/DRW-0027.md T03
```

## 这个缺口是什么（出图核对时发现的，不是测试红发现的）

`REQ-171` / `AC-197/c2` 的判据是「首次注册干跑须带完整 64 位 `drawing_hash` 与带时区 `at` 且**不晚于注册时刻**」。
现状：

- `src/codist/drawing_relations.py::_check_dry_run` 只校验 `drawing_hash:` 是 64 位、`at:` 带时区**格式**，
  **完全没有比较 `at` 与注册时刻**；
- `src/codist/dry_run.py` 里的 `E_DRY_RUN_LATE` 只在「已落账后再调 `dry_run.run()`」这条路径生效，覆盖不到首次注册。

所以「把 `at:` 写成明天」现在能顺利注册。T03 就是补这个门。

## 写集（只许改这三个）

| 文件 | 动作 |
|---|---|
| `tests/test_dry_run_timestamp_gate.py` | **新建**：先红后绿。至少覆盖：①`at` 晚于注册时刻 → 首次注册被拒；②`at` 等于/早于注册时刻 → 放行；③`at` 合法但 hash 不是这一稿 → 仍按既有 `E_DRY_RUN_OPEN` 拒；④既有 `E_DRY_RUN_MISSING`/`E_DRY_RUN_OPEN` 语义零变化 |
| `src/codist/drawing_relations.py` | `_check_dry_run` 增加「`at` ≤ 注册时刻」判定（拒绝码沿用既有口径，别新造错误码；若必须新增，先在 `report.md` 里说明并只加一条） |
| `tests/change_support.py` | `write_dry_run` 里硬写的 `2026-11-24` 晚于 `base_block` 的 `2026-11-05`，与新门冲突——改成不晚于注册时刻的值，**不改任何既有断言的语义** |

## 硬规矩

1. **先红后绿**：第 1 步必须让新测试先失败（AssertionError，不是 ImportError），红输出存 `run/01-red.out`。
2. **不许放宽既有门**：`E_DRY_RUN_MISSING`、`E_DRY_RUN_OPEN`（hash 不符 / `at` 格式非法 / 缺口未处置）三条判据的强度一字不许降。
3. **注册时刻的口径**：用「注册流程当下可注入的时钟」，不要读系统墙钟硬编码；测试里用一个固定时钟。
4. `drawing_relations.py` 行数不受 400 限制（它已超，属既有基线），但**不许用折叠语法绕 AST**（D-CH21）。
5. 不跑全量套件（督导跑）；不写 Git；不动 `prd/ arch/ drawings/ ledger/ reviews/ reqdiscuss/`。

## 验收

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
New-Item -ItemType Directory -Force -Path dispatch/DRW-0027/T03/run | Out-Null
py -X utf8 -m unittest tests.test_dry_run_timestamp_gate 2>&1 | Tee-Object -Append dispatch/DRW-0027/T03/run/gates.log
py -X utf8 -m unittest tests.test_drawing_relations tests.test_drawing 2>&1 | Tee-Object -Append dispatch/DRW-0027/T03/run/gates.log
py -X utf8 -m unittest tests.test_drawing_archive 2>&1 | Tee-Object -Append dispatch/DRW-0027/T03/run/gates.log
py -X utf8 dispatch/M9/gates.py --milestone M8 --no-suite 2>&1 | Tee-Object -Append dispatch/DRW-0027/T03/run/gates.log
```

判据：新测试全绿；既有图纸相关测试模块全绿（**一条既有断言都不许改语义**）；13 门禁全 `exit=0`。
另外**复跑一次 `AC-197/c2` 的原命令**（`tests.test_drawing_relations.DryRunGate.test_dry_run_header_requires_full_hash_and_tz_at`）并贴结果。

## 自评审

写 `dispatch/DRW-0027/T03/review-task.md`（findings 必须引用图纸 `expect`/`must_not` 或 PRD `AC-197` 的 case），然后：

```powershell
py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0027/T03/review-task.md --out dispatch/DRW-0027/T03/review-r1.md --model gpt-6.2-astra --timeout 1800
```

P0/P1 修完再复审，最多 3 轮。

## 交付

`dispatch/DRW-0027/T03/report.md`：首行 `STATUS: done|blocked`，含逐条步骤结果、验收证据、
改了哪几行、`git status --porcelain`、自评审计数、遗留项。
