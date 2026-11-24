drawing_hash: 097f368c87f92780455e43ff9d8d847867a84e2919ef9f5b071491de4b5c756f
# 干跑结论：有缺口
## P1（必须改）
1. [`T02.declarations.modified`，`dispatch/M8/M8B/DRW-0024.rev3.block.json:776`] `tests/review_fakes.py` 在 `c8e5558` 的父树中不存在，实际是新增，不是修改。rev3 原样继承了 rev2 的错项。→ 移到 `created`，重算哈希并复核；修后不再称“只重钉”。
2. [`T04` / AC-23，`dispatch/M8/M8B/DRW-0024.rev3.block.json:1152`] `reviews/RV-0007.json` 引用的束、diff、样例和透镜作答都在本机，但都不在 HEAD；干净检出无法仅凭 Git 复验正例。→ 将夹具纳入版本控制，或提供可复现的生成步骤；保留原验收命令。
3. [`drawing check --stage list`] 未核。白名单命令退出 `1`，提示 `No installed Python found!`，校验器未启动。→ 在有项目解释器的环境重跑，确认退出 `0` 再签。

## P2（建议改）
1. [`confirmation.at`，`dispatch/M8/M8B/DRW-0024.rev3.block.json:1621`] 候选填的是 2026-11-24 12:00 +08:00，早于 ARCH rev31 在同日 13:26:54 +08:00 落账。→ 正式确认时填实际签署时间。
2. [`dispatch/M8/M8B/DRW-0024.rev3.md:44`] 正文仍说 T04 不改评审夹具，但 `34af6eb` 实际按 `dispatch/DRW-0024/T04/ruling-1.md:7` 的特批修改了 `reviews/RV-0007.json`；同提交的账本变动是督导事件 seq 395–400。→ 在审计说明里单列这两项，不混入普通施工声明。

## 我确认没问题的点（简短）
- **只动钉子**：候选 MD 与独立 JSON 块逐字一致。相对 seq 406 对应的 rev2，机器块仅变更 `revision`、`architecture.arch.revision/hash`、`confirmation.at/capability_ref/drawing_hash`；其余逐字相同。候选哈希已按仓库规范独立复算。
- **双钉**：`architecture.arch` 与 `arch/ARCH-0001.md:1030` 的 ARCH-0001 rev31 一致，重算 hash 命中 `ledger/current.jsonl:409`；`prd` 仍是 PRD-0001 rev37，hash 命中 `ledger/current.jsonl:325`。
- **声明**：比对提交及其父树，T01、T03、T04、T05 的声明内路径及增改分类都相符；T02 仅有上述错项。定位见候选块的 `tasks[].declarations`。
- **消费与契约**：`T02/D-01`、`D-02` 均无 `consumes`；`EP-02.consumes` 的 `code_bundle#CodeBundle` 确实被测试构造并序列化（`tests/test_review_lenses.py:35`），生产者 T01 先于 T02 完成（seq 384 → 395）。`T02/D-01.shape` 明定 `codist/discipline@1`（`arch/discipline.json:2`）为唯一权威。
- **范围与验收**：`scope`、覆盖 10 条 AC 的 26 个 `steps[].run.cmd`、全部 `entrypoints[].invoke/e2e` 和 `wiring[]` 均与 rev2 逐字相同。