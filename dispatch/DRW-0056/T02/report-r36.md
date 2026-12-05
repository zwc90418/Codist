# DRW-0056/T02 R36 施工报告

**结论**　4 项目标通过 3 项，另 1 项卡在跨操作读取计划的测试断言。8 项冻结失败的名称与顺序逐行吻合。文档套件共 38 项，8 个失败、1 个错误，尚未收口。

## 逐项证据

| 测试 | 根因与改法 | 证据 |
| --- | --- | --- |
| `test_axes_and_registry_share_operation_view` | 三轴核对已注册候选时绕过会话，另开账本和注册表。改为由三轴调用会话的注册哈希解析器。[review_model.py:251](../../../src/codist/review_model.py#L251) · [review_checks.py:1721](../../../src/codist/review_checks.py#L1721) | 通过。`verified_events()` 调用 1 次，事件计数及 stage 均与该视图一致。 |
| `test_operation_reads_with_provisional_history` | 第二次账本验证重复读取两条 provisional 事件的 ARCH。由上条修复消除整轮重复验证。[doc_snapshot.py:121](../../../src/codist/doc_snapshot.py#L121) | 通过。账本完整性读取 `[1, 1]`，评审材料 ARCH 另读 1 次，单路径最大读次不超过 3。 |
| `test_merged_prior_outcomes_are_cached` | 正整数键 `3` 通过形状检查，虽不属于候选的已注册前版。归并入口先校验全表键，再归并，错误返回阻断 finding。补齐目标测试遗漏的 `Mapping` 导入。[review_checks.py:824](../../../src/codist/review_checks.py#L824) · [test_doc_review_run.py:6332](../../../tests/test_doc_review_run.py#L6332) | 通过。非法链键被拒并零派发，同版验证结果走已有节点缓存。 |
| `test_verified_machine_facts_on_all_entries` | ARCH 快照校验拒绝后，事实适配层把 stale 归为通用读取故障，影响面又输出空组件列表。现保留快照 finding，拒绝结果省略未能验证的 `arch` 字段。[review_checks.py:725](../../../src/codist/review_checks.py#L725) · [doc_facts.py:159](../../../src/codist/doc_facts.py#L159) | 正常 `["core"]`、篡改 `E_REVIEW_RECORD_STALE`、图纸投影字节变更被拦均验证通过。原测试在第二个操作读已删除的计划时出现 `KeyError: 'milestones'`。[blocked-r36.md](blocked-r36.md) |

## 操作级读取

`open_operation()` 为评审输入创建一个 `SnapshotSession`。`events()` 首次调用验证账本并保存事件列表。三轴计数、`stage_from_events`、已注册候选哈希核对、上游快照和机器事实沿用该列表。PRD delta 的独立入口也用同一会话计算档位与影响面。注册表按 kind 缓存，评审材料按路径缓存。账本仍对两个 provisional 事件各做一次 ARCH 完整性读取，`ratchet_inputs` 读取路径未改。[doc_snapshot.py:121](../../../src/codist/doc_snapshot.py#L121) · [review_checks.py:751](../../../src/codist/review_checks.py#L751)

独立探针在同一次操作首次读取计划字节后删除文件，该操作仍得到 `["M1"]`，计划物理读取 1 次。随后开启新操作，新操作看到计划缺失。

## 回归与范围

- `tests.test_doc_review_run` 运行 38 项。8 个 `FAIL:` 条目与 `baseline-r36-frozen.txt` 逐行相同。另有 1 个目标错误，三项通过的目标定向复跑为 3 项 OK。
- `tests.test_m6_review` 运行 66 项，3 个失败、0 个错误。三个失败与 R35 发布权限阻塞同名。[blocked-r35.md](blocked-r35.md)
- 五组关联回归运行 93 项，15 个失败、3 个错误，与 R35 记录一致。单跑 `test_milestones`、`test_review_model`、`test_milestones_confirm` 共 45 项 OK。[report-r35.md](report-r35.md)
- `git diff --check -- src/codist tests` 退出 0。

本班未改账本、图纸、ARCH、`reviews/`，未追加事件、未运行 `codist.arch register`、未提交 Git、未碰 0058/0059。测试文件只补一条局部导入，未改任何测试断言。
