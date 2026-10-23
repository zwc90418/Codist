# 派工记录：DRW-0002 / T01

| 项 | 值 |
|---|---|
| 图纸 | `drawings/DRW-0002.md` **rev13** |
| drawing_hash | `df4b043610c01a81b8341581408cbb45dbb426bec457efc546a0ee830840b1e8` |
| 账本 | `drawing.validated` **seq 59** |
| 任务 | **T01**「声明闭集、schema 升位与注册口」（10 任务里的第 1 个，`depends_on: []`） |
| 任务书 | `dispatch/DRW-0002/T01/prompt.md`（本目录） |
| DSH 会话 | `session-6dbc9bce-11df-4bb6-81cb-e9fed5ab9f8a` |
| 派工时刻 | 2026-10-24 00:52 +08（`16:52Z`） |
| 派工依据 | rev12 双路评审均判「能派」；rev13 只修两路报的 6 条 p2/p3 + 版本字面，DSH 复审"可以签"；codex/DSH delta 确认见 `review-rev13-*.md` |

## 范围（只做这些）

- 交付 D-01…D-05；步骤 C-01…C-11 全部真跑并留收据。
- 允许写：`authority_of` 指向的 `src/codist/{drawing,drawing_schema,drawing_codes,declarations}.py`、`created` 列出的文档与测试/夹具、`docs/PROGRESS.md`（只经 `plan --write`）。
- 禁止：`prd/**`、`reqdiscuss/**`、`drawings/**`、`ledger/**`（事件只由校验器写）、别的任务文件。

## 派工后的验收

1. 收 `dispatch/DRW-0002/T01/receipt.md` 与最终报告（C→命令→退出码、变更文件、提交哈希）。
2. 督导复跑：`drawing check` 两图、`plan --check`、全量 `unittest`、`ledger verify --full`。
3. 通过则进 T02；失败只回退本任务改动，不改合同。

