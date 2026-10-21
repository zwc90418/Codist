# codist

施工链工具：需求（PRD）→ 图纸 → 账本 → 督导 → 派工 → 评审。

- 目标与设计结论见 `docs/HANDOFF.md`
- 双机接续见 `docs/HANDOFF_TWO_MACHINES.md`
- 项目规则见 `AGENTS.md`
- 写图 agent 的说明见 `skills/codist-drawing/SKILL.md`
- 已知待办见 `docs/TODO.md`

## 状态

2026-10-21 回到需求讨论阶段：上一版 PRD 与图纸已删除（审计见 `docs/AUDIT_PRD_COVERAGE.md`，60 条原始条款只覆盖 19 条），现在以 `reqdiscuss/` 为唯一输入源重谈需求。

已落地：

- PRD 校验、确认与注册（`codist/prd@2`，27 个 reason code）；需求必须带 `source_refs` 回指讨论锚点。
- 图纸校验器：除接线外还校验每个任务的 `deliverables` / `expected` / `must_not`（`codist/drawing@1`，46 个码）。
- 账本：追加事件、校验哈希链。
- 需求覆盖门禁（`codist.sources`）：把讨论记录机械切成锚点，逐条判定；`prd register` 在账本没走通时拒绝注册。
- `codist.plan`：从 PRD 与图纸生成人读的进度报告。

下一步：`reqdiscuss/codist/` 的 139 个锚点已全部判定（74 条 `to_prd` 归入 30 组，见 `docs/TRIAGE.md`），下一步是出下一版 PRD。账本的 fold / 轮转 / 归档仍未做。

## 开发

```text
{python} -m unittest discover -s tests -t . -v          # 从仓库根目录，无需安装
{python} -m codist.sources index                        # 列出讨论锚点与 id
{python} -m codist.sources check --prd prd/PRD-0001.md  # 覆盖账本 + 双向核对
{python} -m codist.prd check prd/PRD-0001.md            # 只读校验
{python} -m codist.prd register prd/PRD-0001.md         # 校验 + 覆盖门禁通过后注册
{python} -m codist.drawing check --stage list drawings/DRW-0001.md   # 确认前自检
{python} -m codist.drawing check drawings/DRW-0001.md                # 确认后落产物
```

## 目录

| 路径 | 用途 |
|---|---|
| `reqdiscuss/` | agent 与用户的原始需求讨论记录（PRD 的**唯一输入源**），含每个项目的覆盖账本 `coverage.json` |
| `prd/` | 已注册的 PRD 正文 |
| `drawings/` | 施工图纸（md）与其校验产物（json） |
| `ledger/` | 事件流水（追加写） |
| `src/codist/` | 代码 |
| `tests/` | 离线测试与假 worker/评审夹具 |
| `skills/` | 面向 agent 的写图说明（`codist-drawing/SKILL.md`） |
| `docs/` | 设计、交接、格式说明 |
