# DRW-0015 T01 收据 — next 阶段判定与唯一建议动作

- 图纸：`DRW-0015` rev2，`drawing_hash=3a2117ba349e10a8de46c9fb2ced27e3424ad421646b2c9028c8efac37b1b975`
  （`drawing.validated` seq188，M5）。
- 任务：T01（build），AC-49 / REQ-32。
- 执行时间：2026-11-07（Asia/Shanghai）；解释器 `py -3`；`$env:PYTHONPATH=F:\codist\src`。
- 原始命令与退出码：`dispatch/M5/D2/logs/tasks-final.log` 的 T01 段。

## 1 逐条运行

| step | 命令 | 实际退出码 | 关键 stdout |
|---|---|---|---|
| C-01 | `py -3 -m codist.next` | **0** | `阶段: dispatch` / `建议动作: 派工 DRW-0015/T01「next 阶段判定与唯一建议动作」` / `skill: codist-supervisor` / 非空阻塞原因 |
| C-02 | `py -3 -m unittest tests.test_next` | **0** | `Ran 5 tests … OK` |
| C-03 | `py -3 -m unittest tests.test_next_stage` | **0** | `Ran 13 tests … OK` |

## 2 交付物与证据

- `src/codist/next.py`：CLI 接线；默认路径输出阶段、唯一动作、skill、阻塞原因；`--preflight` 懒加载 `next_model`。
- `src/codist/next_model.py`：T02 的纯判定（本任务先交付 `next.py` 以消掉 `E_AC_UNREACHABLE`）。
- `tests/test_next.py`：stdout 确定性、四字段、无墙钟、坏开关退 2、空目录退 0。
- `tests/test_next_stage.py`：空仓库/已注册 PRD/已注册 ARCH/已确认里程碑四类事实；另测图纸正文漂移不得派工 T99。
- 图纸正文漂移：`drawing_hash` / revision 与 `drawing.validated` 不一致时输出「修复图纸漂移并重新注册」，不拿漂移后的任务号派工。

## 3 改动文件

- 新增 `src/codist/next.py`、`src/codist/next_model.py`、`tests/test_next.py`、`tests/test_next_stage.py`。
- 未改 PRD/ARCH/图纸/账本/`docs/**`/`reviews/**`/`reqdiscuss/**`。
