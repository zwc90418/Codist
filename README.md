# codist

施工链工具：需求（PRD）→ 图纸 → 账本 → 督导 → 派工 → 评审。

- 目标与设计结论见 `docs/HANDOFF.md`
- 双机接续见 `docs/HANDOFF_TWO_MACHINES.md`
- 项目规则见 `AGENTS.md`
- 写图 agent 的说明见 `skills/codist-drawing/SKILL.md`
- 已知待办见 `docs/TODO.md`

## 状态

M1（PRD + 账本 + 图纸校验）：PRD 校验、确认与注册已落地，PRD-0001 已升 rev2（25 个 reason code）并注册；账本可追加事件并校验哈希链；图纸校验器已落地，除接线外还校验每个任务的 `deliverables` / `expected` / `must_not`。`drawings/DRW-0001.md` 已升 rev2 并由 operator 确认，`rev2.json`、`drawings/REGISTRY.json` 与 `drawing.validated` 事件已生成。账本的 fold/轮转/归档仍是下一步。

## 开发

```text
{python} -m unittest discover -s tests -t . -v          # 从仓库根目录，无需安装
{python} -m codist.prd check prd/PRD-0001.md            # 只读校验，安装本包后
{python} -m codist.prd register prd/PRD-0001.md         # 校验通过后注册
{python} -m codist.drawing check --stage list drawings/DRW-0001.md   # 确认前自检
{python} -m codist.drawing check drawings/DRW-0001.md                # 确认后落产物
```

## 目录

| 路径 | 用途 |
|---|---|
| `prd/` | PRD 正文 |
| `drawings/` | 施工图纸（md）与其校验产物（json） |
| `reqdiscuss/` | agent 与用户的原始需求讨论记录（PRD 的输入源） |
| `ledger/` | 事件流水（追加写） |
| `src/codist/` | 代码 |
| `tests/` | 离线测试与假 worker/评审夹具 |
| `skills/` | 面向 agent 的写图说明（`codist-drawing/SKILL.md`） |
| `docs/` | 设计、交接、格式说明 |
