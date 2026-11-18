STATUS: done

A2-1r5：修复 A2-R1-01 复评 r2 的剩余问题。交付物推导用 `command.split()` 与正式执行器一致，模块校验不变；引号和反斜杠反例均登记缺口，不为对应 AC 产出路径。真实 M2 重跑：24 个任务中 23 个有交付物，路径均为 `tests/*.py`，唯一缺口为 AC-55。

复评 r2 已确认 A2-R1-02 修复。本轮 C-01 仍直接断言 M2 原始 stdout，临时根注册正例仍使用生成值。仓库 `codist/drawing@7` rev3（PRD rev33 / ARCH rev19）未改，既有签字块原样保留，待操作员重签。

| 命令 | 退出码 | 证据 |
|---|---:|---|
| `python -m unittest tests.test_scaffold_gate`（C-01） | 0 | `run/dryrun/C-01.out`，8 项通过 |
| `python -m codist.scaffold propose --milestone M2`（C-02） | 0 | `run/dryrun/C-02.out`，REQ-67 草稿含回指 AC-86 的 `tests/test_scaffold_gate.py` |
| `python -m codist.scaffold propose --milestone M2 --prd docs/plan.milestones.json`（W-01） | 2 | `run/negatives/W-01.out`，`E_BLOCK_MISSING` |
| `python -m unittest tests.test_scaffold_gate.ScaffoldTest.test_missing_model_dependency_rejected_by_graph`（W-02） | 0 | `run/negatives/W-02.out`，断言真实 `E_ENTRY_UNREACHABLE` |
| `python -m codist.drawing check --stage list drawings/DRW-0009.md` | 2 | `run/01-check-list.out`，仅 `E_PLACEHOLDER_MISSING` |
| `python -m unittest tests.test_scaffold_gate`（定向复跑） | 0 | `run/02-target-tests.out`，8 项通过；临时根恰好新增一条与候选匹配的 `drawing.validated`，删依赖返回 `E_ENTRY_UNREACHABLE` 且无注册写入 |
| `python dispatch/A2-DRW-0009/capture_evidence.py` | 0 | `run/dryrun/summary.json`、`run/negatives/summary.json`、`run/facts.json` |

- `drawing_hash`（本轮重算，图纸未改，排除 `confirmation`）：`4324391cdfbf59b8df9674e7f8871ad2b926884f3e8e2a0e784bba7a57f62bf6`
- Markdown（含既有签字块）：`9468` 字节；SHA-256 `28b7cb94f2509c3cfabb1708d0acc5c3f57e889a81394bb56a152660d21340d8`
- 计数：1 任务、2 步、2 接线、1 入口。收据：`receipt.md`；干跑记录已更新 rev3，绑定重算哈希前缀，rev1/rev2 原字节不变。
- 未给仓库图纸签字或注册，未写仓库账本或评审文件；未发起评审、未运行全量测试、未操作 Git。
