drawing_hash: 71e977cac1dda7f38b4f486f7ad8b686bc86b21ce03514774008c349fc6c71f1
# 干跑结论：有缺口
## P1（必须改）
1. [`T02.declarations`：`drawings/DRW-0024.md:866`、`dispatch/M8/M8B/DRW-0024.rev3.md:914`] **不是只动钉子。** `tests/review_fakes.py` 从 `modified[4]` 移到 `created[2]`，`reason` 也改了。原 `modified[5]` 至 `[9]` 的 `test_agents_config.py`、`test_code_bundle.py`、`test_review_channel.py`、`test_review_model.py`、`test_worker_contract.py` 各前移一位，各自的 `path` 和 `reason` 不变。除此之外，只差允许的 `revision`、`architecture.arch`、`confirmation`。对照 `c8e5558` 与父树，该文件确为新增：rev2 错分，rev3 改对，但超出本轮授权。→ 若坚持只重钉，恢复 rev2 声明并另列勘误；若保留纠正，先明确授权范围，再改掉第 93 行「声明一字不动」的说法。
2. [`drawing check --stage list`：`dispatch/M8/M8B/DRW-0024.rev3.md:108`] **门禁未核。** 指定命令退出 `1`，启动器报 `No installed Python found!`，校验器未运行；这不是图纸校验失败，也不是 warn。→ 在 `py` 可用的环境原样重跑，确认退出 `0` 后再签。

## P2（建议改）
1. [`dispatch/M8/M8B/DRW-0024.rev3.md:63`、`dispatch/M8/M8B/DRW-0024.rev3.md:73`] rev2 历史说明仍写重钉到 rev31，与已注册机器块及第 91 行矛盾；第 98 行「本身没有错」也掩盖了上述错分。→ 把历史写成 rev2 钉 rev30、rev3 候选钉 rev31，并明确记下声明勘误。

## 我确认没问题的点（简短）
- **哈希与钉子**：候选 md 机器块与 `dispatch/M8/M8B/DRW-0024.rev3.block.json:1` 逐字一致；复算哈希与 `confirmation.drawing_hash` 一致。rev2 机器块哈希和 JSON 字节哈希均与 `ledger/current.jsonl:406` 一致。候选 `architecture.arch` 的 ID、版本及复算哈希匹配 `arch/ARCH-0001.md:1030` 和 `ledger/current.jsonl:409`；`prd` 仍是 PRD-0001 rev37，哈希匹配 `ledger/current.jsonl:325`。
- **声明回登**：逐路径对照提交与父树，T01 `e9e0d1f`（2 新建/5 修改）、T03 `ec9a6b7`（3/6）、T04 `34af6eb`（4/14）、T05 `18623d5`（2/6）的 `declarations.created/modified` 均对得上。T02 `c8e5558` 的 12 个路径齐全，类别仅有 P1 所述差异。T04 另有两条提交变更未列入普通声明：`reviews/RV-0007.json` 有 `dispatch/DRW-0024/T04/ruling-1.md:7` 特批，`ledger/current.jsonl:395` 起只追加了督导事件 seq 395–400。
- **消费边与纪律**：`T02/D-01`、`D-02` 均无 `consumes`（`dispatch/M8/M8B/DRW-0024.rev3.md:806`）；`EP-02.consumes` 指向 `code_bundle#CodeBundle`，实际入口用 `build_bundle` 生成该对象，再经 `review run` 消费其 `code_facts`（`tests/test_review_lenses.py:32`、`src/codist/review.py:810`）。T01 声明产出该符号，T02 显式依赖 T01（`dispatch/M8/M8B/DRW-0024.rev3.md:557`、`dispatch/M8/M8B/DRW-0024.rev3.md:659`）。`D-01.shape` 明写 `arch/discipline.json` 的 `codist/discipline@1` 是唯一权威（`dispatch/M8/M8B/DRW-0024.rev3.md:811`）。
- **范围与验收**：`scope`、覆盖 10 条 AC 的全部 26 条 `steps[].run.cmd`、`entrypoints[].invoke/e2e` 和整个 `wiring[]` 与 rev2 逐字相同（`dispatch/M8/M8B/DRW-0024.rev3.md:430`、`dispatch/M8/M8B/DRW-0024.rev3.md:476`、`dispatch/M8/M8B/DRW-0024.rev3.md:244`、`dispatch/M8/M8B/DRW-0024.rev3.md:336`）。