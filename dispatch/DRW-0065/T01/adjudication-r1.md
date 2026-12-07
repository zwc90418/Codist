# DRW-0065/T01 · propose_pending 裁决 r1

结论：批准一次有界续派，仅用于恢复宿主自审并完成正式评审链；不是 accept。

## 已核验事实

- 账本 `dispatch.ended seq=2032` 绑定 dispatch `D-d3f36e3f734d439ca7bfdab653f6d1d4`、run `49df5e71b4314065963951381e91c39e`，终态 `propose_pending`。
- worker 的 17 个注册门禁均达到预期退出码：C-01/C-02/C-03/C-11/C-12/C-09 预期红，其余 11 项预期绿；denylist `checked=964, changes=[], errors=[]`。
- 第 1 轮宿主自审失败：`status=failed`、`code=E_FIELD_MISSING`、`reason=input_incomplete`、`report=null`。失败路由为旧优先级 agy `gemini-4-carbon-high`。
- 当前 review 优先级已改为 Codex `gpt-6.2-sol/high` 第一、agy `gemini-4-carbon-high/high` 第二，配置校验通过。
- T01 尚无 `task.completed` / `task.accepted`；当前提案未裁决。

## 裁决与边界

- `proposal_decision=continue`。
- 保留现有施工结果与门禁证据，按当前新 review 优先级续接同任务宿主自审；只修复正式评审提出的 findings，不重做已通过的合法化链。
- 本次续派不构成验收，不写 Git，不合并 PR #3；正式 `report.md`、自审/评审证据与督导独立复跑完成前不得 accept。
- 若新 review 通道仍无法提供结构化作答，则再次以确切证据停机，不盲目重复派发。
