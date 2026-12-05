# M7B T3-FIX：按 astra r1 修 T3（P0=1 / P1=5 / P2=3）

你是 T3 修复 worker。只改 T3 写集；不碰 T1/T2/T0/PRD/ARCH/图纸/账本/评审/REGISTRY/Git，不调用 codex。P0 是强门可绕过，必须先修。

## 必读

- `dispatch/M7B/T3/review/codex-r1.md`
- `dispatch/M7B/T3/prompt.md`、`draft-report.md`
- 当前代码：`impact_points.py`、`impact_cone_inputs.py`、`impact_cone.py`、`arch_impact.py`、`tests/test_impact_cone.py`、T0 `arch/impacts/...rev26.json`

## 允许写

- T3 写集（三新模块、`arch_impact.py`、`arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json`、`tests/test_impact_cone.py`、docs/capability/trace、`dispatch/M7B/T3/**`）
- 不改 T1/T2 文件、`prd/**`、`arch/**`（除 impact 记录）、`drawings/**`、`ledger/**`、`reviews/**`、`OWNERS.json`、`arch/ratchet*`。

## 逐条

**P0 强门可绕过**：
- 四点位进入通道/授权判定**之前**，对“有新对且有修改/删除 REQ/AC”强制要求 `schema=codist/impact@2`；缺合规 `@2` 直接 `E_IMPACT_HOLD`，不允许 `major`/grant 放行。
- 封住实际写入入口：`impact.py` 不能再为适用新对写 `@1`；历史 `@1` 只读保留。`prd/arch register` 本身仍不因下游阻塞。
- 补旧 CLI 回归 + 有效授权四点位用例。

**P1**：
1. 输入清单完整性：记录时绑定“上一对 + 当前对 + 记录时全部最新已注册图纸”，不是只列当前；`compute` 不得把单版本同时当基线/当前；缺基线/删图重算哈希必须拒绝。
2. 旧图认领：按钉住的 `(rev,hash)` 取真实正文 `scope`，旧∪新认领；补旧图升版摘除认领、仅 `scope` 认领两反例。
3. 二阶闭包：同组件模块扩展放进同一闭包迭代直到定点；补只靠该边可达的任务断言，并更新 T0 记录/答复。
4. 四点位证据复核使用钉住的图纸索引，不读当前 `drawings_index(root)`；后来新增/升版图纸不能改 `diff.drawings.affected`；补对照。
5. `record --write`：按钉住图纸计算 affected/milestones，允许填必要里程碑；写前执行与消费者一致的记录/证据校验；以写后 `level_state` 无错为准。
6. P2：`record --write` 不固定 `revision=1`；同内容幂等，不同内容拒绝覆盖或下一条修订（T0 一次性原路径升级例外）；测试临时账本的期望图纸集从独立真实账本截面构造，不从被测记录 inputs 自证；`draft-report` 单列 `423 != 402` 的 T3 新增 21 CLI 能力计数，申请同步 `test_capability_claim_binding`，不归 T0/T1/T2。

## 验收

```text
py -3.12 -m unittest tests.test_impact_cone -v
py -3.12 -m unittest tests.test_arch_impact_diff tests.test_impact_prd_readonly tests.test_impact_matrix tests.test_layers -v
py -3.12 -m unittest discover -s tests -t .
py -3.12 -m codist.arch check arch/ARCH-0001.md
py -3.12 -m codist.impact_cone check --pair PRD-0001.rev35__ARCH-0001.rev26
```

真实仓 `check --pair` 若因 T0 未注册仍 `E_IMPACT_CONE_MISMATCH`，记录真实原因；不得用未注册账本伪造通过。行数：三模块 ≤300/200/350，`arch_impact` 净增 ≤0。
完成写 `dispatch/M7B/T3-FIX/fix-report.md`，更新 `T3/draft-report.md`；回复 `T3FIX_DONE` 或 `BLOCKED`。
