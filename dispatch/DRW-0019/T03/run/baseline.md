# 派工基线（督导写，worker 只读）

- 派工时刻：2026-11-14 09:5x +08:00；任务：`DRW-0019/T03`（图 rev4，seq240；依赖 T01 已完成）
- 认领：AC-40 / AC-41 / AC-42 / AC-43 / AC-46 / AC-47 / AC-48（REQ-29 / REQ-30 / REQ-31 / REQ-33）
- prompt：`dispatch/DRW-0019/T03/prompt.md`
- 前置提交：`d0e240c`（DRW-0019/T01：findings / prompts/review.md / p2 收口门）

## 派工时**不存在**的文件（worker 产生前应保持不存在）

- `src/codist/rules.py`
- `tests/test_rules_injection.py`、`tests/test_skills_inventory.py`、`tests/test_plan_report.py`
- `tests/doctor/`、`tests/plan/`、`tests/fixtures/rules/`、`tests/fixtures/plan/`、`tests/fixtures/skills/`
- `skills/router`（或等价路由片）、`skills/{requirements,prd,review,supervisor}/`
- `dispatch/M6/manual.jsonl`
- `dispatch/DRW-0019/T03/report.md`、`blocked.md`、`propose.md`、`codex-r*.md`、`run/gates.log`

## 派工时的事实（督导实测）

- `skills/` 只有 `skills/codist-flow/SKILL.md`（310 行）
- `plan --check` exit 0；`doctor` 存在但无 `--skills` 自检
- `prd check` exit 0（0 block，117 基线 warn）；`drawing check` 两图 pass；`registry 109`
- 全量套件：`Ran 2638 tests OK`

基线能证明"派工时这些文件不存在"，**不能**证明"之后没有短暂写过"。
