# DRW-0064 rev1 干跑记录

drawing_hash: 09bbf2e59438c2b2b5c7340ea64f47e70a2373db8f5495ba683204b0443081bd
at: 2026-12-05T13:58:00-05:00

> 本记录只覆盖注册前干跑。C-01..C-08 与 C-20..C-28 是施工后由 worker 实跑的证据；干跑不声称执行过它们。新模块、新测试与生产写链迁移均为施工交付物。

## 缺口清单与逐条处置

1. `ledger_time_view.py`、`supervisor_lineage.py` 与两组新测试尚不存在。
2. 九类消费者、写者与 AST 单一所有者尚未迁移。
3. 正式评审事实桥接与 `BLOCK_CODE_TABLE@3` 尚未实现。
4. rev40 的 M10C after M10B 导致地基图无法注册。
5. M10C 常设棘轮授权此前缺失。

| 编号 | 缺口 | 处置 |
|---|---|---|
| 1 | 两个纯域模块与新测试不存在 | T01/T02 分别交付；干跑按施工前基线记录，不提前声称通过 |
| 2 | 时间/可见性迁移未做 | T01 原子交付写者、九消费者、AST 门与恢复不变性 |
| 3 | 谱系与评审事实桥未做 | T02 在 T01 验收并完成 GitHub 同步后交付 |
| 4 | M10C 前置死锁 | 已确认 plan rev41 / seq 1893：M10C after M10A，M10B 仍 after M10A；需求归属与正文不变 |
| 5 | M10C 棘轮授权缺失 | 已记 `grant.recorded` seq 1894，scope=`ratchet_headroom@1/M10C`，仅作 ledger_store/flow_model 安全余量，逐例审批 |

## 注册前已跑门禁

- `{python} -m codist.milestones check docs/MILESTONES.draft.md --json` → `[]`。
- `{python} -m codist.milestones confirm docs/MILESTONES.draft.md --json` → `milestones.confirmed` seq 1893，plan rev41，digest `95114201e2d5973b16b8c656d34d9c5361c1361abbf72ac8819f13b34244a354`。
- `{python} -m codist.drawing check dispatch/M10/DRW-0064.rev1.md --stage list --json` → `[]`。
- `{python} -m codist.drawing check dispatch/M10/DRW-0064.rev1.md --stage full --json` → `[]`。
- `reviews/DRW-0064.rev1.placeholder.json` 已由官方生成器落盘，绑定本稿 drawing_hash。

## 预算与写集核对

- 新模块各 ≤400 行；测试文件无 400 行硬顶。
- `ledger_store.py` 422/423、`flow_model.py` 413/413，仅这两份可使用 M10C 常设棘轮授权；其它已封顶文件净增 ≤0。
- T01 写集 50 条、T02 写集 17 条，逐项列在机器块 `declarations.writes`；不整包提交、不夹带历史 WIP。
- 不写 `ledger/**`、`prd/**`、`arch/**`、`drawings/**`、`reviews/**`、`dispatch/**`、`run/**`、`.git/**`、`.codist/**`。
- T01 正式验收后先按督导篇 §5.1 完成 GitHub 提交、push、PR、合并与同 SHA 核对，再激活 T02。
