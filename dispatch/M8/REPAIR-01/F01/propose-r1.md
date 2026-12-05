**F01：`STATUS: propose`。** 回执已写入 `dispatch/M8/REPAIR-01/F01/report.md:1`，补丁未提交。

- 干跑解析探针从 `[]` 变为 `[1, 2]`，仅有 `rev1` 的记录现会被拒绝。六条指定用例通过；关系测试 44 项、体检测试 22 项全绿。`drawing_relations.py` 实测 341 行，净减 56 行；`drawing_audit.py` 364 行。ARCH 检查退出 `0`。
- 相邻套件 135 项中 134 项通过；唯一失败 `GateLiveness.test_c5` 在未修改的基线上也报出完全相同的 34 个未分类码。
- 实图快照：`DRW-0024` 退出 `2`，既有干跑记录因重复编号和缺少处置报 8 条 `E_DRY_RUN_OPEN`，待督导补记录；`DRW-0023` 退出 `0`。原记录未改。

末轮评审仍有一条 P1：指定搬迁形成 `drawing_relations → drawing_audit → drawing_relations` 依赖环。请督导授权改用无反向依赖的既有模块，或扩大写集以调整检查器装配。