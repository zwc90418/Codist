P0: 0
P1: 5
P2: 1
结论: CHANGES_REQUESTED

[P1-1] [候选:742](F:/codist/dispatch/M5/D1/DRW-0015.candidate.md:742) — **派工骨架与 ownership 合同冲突尚未关闭，需督导裁决** — 默认阶段判定已移入 `next`，但[派工单:40](F:/codist/dispatch/M5/D1/prompt.md:40)明确要求纯函数判定在 `next_model`；报告也承认该调整待裁决。消除重复 `authority_of` 不等于解决职责合同冲突。修法：督导明确批准当前拆分，并同步 `architecture.modules[].responsibility`、任务交付合同；或裁定重分任务、AC 与依赖。不能恢复双属主，也不能降为 P2。

[P1-2] [候选:966](F:/codist/dispatch/M5/D1/DRW-0015.candidate.md:966) — **新发现：T02 创建的测试实际归 T01** — `tests/test_next_preflight.py`、`tests/test_next_preflight_readonly.py` 按[模块测试匹配规则](F:/codist/src/codist/ownership.py:465)匹配 `next`，属主为 T01；`created` 不能覆盖此归属，会被全局属主检查拒绝。修法：改名为 `test_next_model_preflight.py`、`test_next_model_preflight_readonly.py`，同步 T02 的 `steps[].run.cmd`、`deliverables[].name`、`declarations.created[].path`。

[P1-3] [候选:1255](F:/codist/dispatch/M5/D1/DRW-0015.candidate.md:1255) — **删除 modified 后，安装配置仍无写权** — `pyproject.toml` 仅在 T04/D-02 中列出；全部任务均无 `writes`，该文件也不属于声明模块或当前 OWNERS。`deliverables[].name` 不授予写权，实际修改仍会被 [ownership.py:974](F:/codist/src/codist/ownership.py:974) 拒绝。修法：补 `T04.declarations.writes: ["pyproject.toml"]`；不要等施工后再补合同。

[P1-4] [候选:1838](F:/codist/dispatch/M5/D1/DRW-0015.candidate.md:1838) — **AC-131 下限仍缺真实消费者接线合同** — 已补 C-05、D-07、X-03，但 `impact.py` 的交付范围仍只有 `prd-candidates`；W-12～W-14 也只描述候选生成。纯函数下限测试通过，仍不能证明现有影响记录检查消费新候选集。修法：在 T07/D-01 明确影响记录检查入口调用候选生成及下限判定；补对应 wiring，并将 C-05/X-03 明确为真实检查入口的消费者测试：映射命中模块/组件后，漏项退出 2，相等及加宽退出 0。

[P1-5] [候选:1173](F:/codist/dispatch/M5/D1/DRW-0015.candidate.md:1173) — **AC-128 安装隔离要求未落入机器块** — 错误退出 2 已补齐，但 C-04、D-05 仍仅写“安装后等价”；机器块没有清除 `PYTHONPATH`、离开仓库根的约束。修法：在 C-04 的 `action`、D-05 的 `shape` 写明隔离安装环境，并新增绑定 C-04 的 machine 断言，验证 console script 与 `-m` 的输出和退出码。

[P2-1] [候选:2112](F:/codist/dispatch/M5/D1/DRW-0015.candidate.md:2112) — **T08 执行上下文仅部分修复** — `test_m5_progress.py` 已补交付，但 `must_not` 和步骤仍未明确 init 独立空目录、其他命令完整临时副本；C-09 的门禁清单也仍笼统。修法：在相应 `action`、测试交付物 `shape` 和 `must_not` 中补齐 cwd、夹具、具体门禁命令，并限定 `plan --write` 只在副本执行。

上一轮逐条复核：

| 原编号 | 状态 |
|---|---|
| P0 | 原为 0，本轮仍为 0 |
| P1-1 | 已关闭：机器块 forbidden 已移除 src/tests |
| P1-2 | 部分关闭：重复属主已消除；合同裁决未完成，另发现测试属主冲突 |
| P1-3 | 部分关闭：非法 modified 已删除；pyproject 写权未补 |
| P1-4 | 已关闭：改用 `prd_digest(requirements, acceptance)` |
| P1-5 | 已关闭：幂等测试交付、created、内容断言齐全 |
| P1-6 | 部分关闭：测试已补，真实消费者接线仍缺 |
| P1-7 | 部分关闭：错误码已明确，安装隔离未落实 |
| P2-1 | 部分关闭：progress 测试已补，执行上下文仍缺 |
| P2-2 | 已关闭：不预填成功 seq，report 已存在并记录阻塞 |

7 条 AC 均与各主任务 C-01 **逐字匹配**。AC-49 保留裸模块；AC-126 正确使用 `{python} -m codist next --preflight --json`。AC-49 的 machine 断言绑定 T01/C-02、C-03 内容测试；AC-128 绑定 T04/C-02、C-03、C-05，没有拿裸模块或 `--help` 单独冒充内容断言。

当前顺序为 `T01 → T04 → T02/T03/T05/T06/T07 → T08`。按候选现有合同，默认阶段逻辑由 T01 自足实现，预检分支懒加载 T02 的 `next_model`，**该路径没有顺序倒置**；但职责迁移仍须上述裁决。T03 仅拥有 `bootstrap`、T04 仅拥有 `__main__`；EP-03 的 `created_by:T03`、`resolution_by:["T04"]` 符合现有外部属主规则。T08 七个 e2e、七项直接依赖和受理前置均完整。

两个图外阻塞仍存在：`src/codist/next.py` 和 `reviews/PRD-0001.rev21.review.json` 均不存在。须由督导解决真实实现前置路径及合法评审记录；“注册后随 T01 交付”不能解除注册前严格门。未发现候选或干跑伪造评审、写 stub、修改 AC 或关闭 strict；关联报告确实记录过 `--no-strict` 诊断，但未将其冒充严格门通过。

以上为只读解析与规则核对，未复跑注册门禁，未修改文件、写账本或执行 Git 操作。