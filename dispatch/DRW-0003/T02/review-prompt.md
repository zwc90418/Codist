# 独立只读评审：DRW-0003 / T02

你是独立评审者，只读。不要修改任何文件、不要跑任何写命令（不要 commit、不要 append 账本）。
仓库根：`F:\codist`。

评审对象：`DRW-0003` 的 T02（合同在 `drawings/DRW-0003.md` 机器块 `tasks[1]`，rev3 已注册，只读）。
交付：`src/codist/closure_model.py`、`src/codist/closure.py`、`docs/closure/M1.json`、
`tests/test_milestone_close.py`、`tests/test_closure_idempotent.py`。
施工收据：`dispatch/DRW-0003/T02/receipt.md`。改动用 `git diff` / `git status` 看（工作树未提交）。

## 判据

1. **L0**：只判“里程碑 REQ 被已注册图 scope 覆盖、AC 被同图任务 traces 认领”；`deferred`/`ac_deferred`
   计入覆盖不计已验证；没有反向判“单图 scope ⊆ 里程碑 REQ”。
2. **L1**：任务证据 + AC verify 逐条复跑，退出码比对；manual AC 只认人工记录或 `ac_deferred`；
   **红转绿控制**的配对规则是否真的只对“同任务、同命令、成对 expect=0”放行，有没有放宽成“非零一律放过”。
3. **锁**：证据复跑在账本锁外，只有 append 在锁内；不允许持锁跑子进程。
4. **confirm 幂等**：同 digest 第二次退 0、不追加；不同 digest 拒；check 与 confirm 的退出码语义
   （0/2/3）是否一致。
5. **证据摘要**：`evidence_digest` 是否确定性（排序、无时间/路径/随机量），是否只摘要输出而不把原文写进账本。
6. **投影**：`docs/closure/M1.json` 是否保留 `ac_deferred` 两条（AC-02→M5、AC-61→M3），是否写成
   “事件是权威、文件是投影”；`deleted ac_deferred → AC 未覆盖` 是否真有测试。
7. **变异测试**：六组变异是否真的各拒一次，还是空跑/同义反复。
8. 有没有改合同禁止的文件、新增错误码、把“缺事件”当“已收口”。

## 输出

按 P0 / P1 / P2 分级，每条给 `文件:行`、问题、为什么、建议改法。最后一句写
**能收** 或 **不能收（P0/P1 未清）**。没有问题的项也要明确写“未发现问题”。
