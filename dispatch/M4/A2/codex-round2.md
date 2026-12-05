结论：本轮仍不通过，存在可绕过影响面门的 P0；第一轮 11 条中 P0-2、P0-4、P1-1 尚未真正闭合。已用 Python 3.12 定向跑 76 条测试，全通过；全量 2003 条仅采信仓内收据，未在本环境重跑。

## P0

- **派工的 `minor` 模块影响可被绕过。** `dispatch.impact_gate()` 只传 `drawing_id/task`，没有把目标图纸的模块集合传给 `check_hold()`；当 `affected.modules` 命中、`affected.drawings` 为空时，真实派工会放行。  
  文件：[src/codist/dispatch.py:382](F:/codist/src/codist/dispatch.py:382)、[src/codist/arch_impact.py:917](F:/codist/src/codist/arch_impact.py:917)。  
  复现：直接调用 `check_hold(..., modules=["core_rule"])` 得到 `E_IMPACT_HOLD`，经 `dispatch.impact_gate()` 得到空结果。

- **账本读取失败在派工和收口入口 fail-open。** `LedgerError/OSError` 被当成“空账本、尚未生效”直接返回，损坏或不可读账本因此可继续派工/收口。  
  文件：[src/codist/dispatch.py:378](F:/codist/src/codist/dispatch.py:378)、[src/codist/closure.py:569](F:/codist/src/codist/closure.py:569)。  
  理由：设计明确要求“账本读不到 → 退 2，不写产物”。

- **`_previous_revision()` 不看账本注册历史，缺历史正文时会误判为首版。** 若 rev3 已注册但正文/快照缺失、当前正文是 rev4，候选为空，`verify_content()` 直接跳过，影响面记录可伪造为空 diff。  
  文件：[src/codist/arch_impact.py:500](F:/codist/src/codist/arch_impact.py:500)、[src/codist/arch_impact.py:602](F:/codist/src/codist/arch_impact.py:602)。  
  复现：虚拟文件中仅保留当前 rev5、无旧正文时，`previous=None`、`level_state` 为 `none`、`check_hold` 不阻塞。

- **同一 `(arch_id, revision)` 改内容后仍可再次注册，并覆盖旧快照。** 查重键包含 `arch_hash`，因此同 revision 不同 hash 会追加第二个事件；快照路径相同，旧事件随后变成 `E_ARCH_SNAPSHOT_HASH`。  
  文件：[src/codist/arch_register.py:72](F:/codist/src/codist/arch_register.py:72)、[src/codist/arch_snapshot.py:50](F:/codist/src/codist/arch_snapshot.py:50)。  
  复现：内存 Ledger mock 中第二次注册返回 `ok=True`，事件数变 2，旧事件快照校验报 `E_ARCH_SNAPSHOT_HASH`。

- **rev3 物化快照没有事件引用或后续 hash 绑定。** `body_for()` 仅按文件名读取，`compute_diff()` 不核对该正文与 rev3 注册事件的 `arch_hash`；物化文件被篡改后可重新生成“自洽” diff。  
  文件：[src/codist/arch_snapshot.py:225](F:/codist/src/codist/arch_snapshot.py:225)、[src/codist/arch_impact.py:489](F:/codist/src/codist/arch_impact.py:489)。  
  现状：`arch rebuild` 不把 `ARCH-0001.rev3.md` 列孤儿（事件中有 rev3 key），但它仍绕过“注册写出并由事件引用”的约束。

## P1

- **PRD 回滚没有核对 `revert_of` 对应 revision 是否真实注册，也没有绑定当前记录的 PRD revision。** 只要有人放置 `prd/<id>.rev<n>.json`，内容相同即可通过；测试夹具本身就是未注册 rev18 的文件。  
  文件：[src/codist/arch_impact.py:581](F:/codist/src/codist/arch_impact.py:581)。  
  内容比较口径（去掉 `revision/confirmation`）本身是正确的；注册关系仍缺失。

- **四个阻塞点的真实接线测试不完整。** `test_impact_matrix` 只覆盖 `check_hold` 的矩阵；真实派工接线仅测 `major`，没有锁住上述 `minor + affected.modules` 漏挡。  
  文件：[tests/test_impact_matrix.py:160](F:/codist/tests/test_impact_matrix.py:160)。

## P2

- `arch/ARCH-0001.rev3.md` 的 hash 与 rev3 事件一致，当前 `rebuild` 无孤儿；但由独立脚本写出且事件没有 `snapshot` 字段，产物来源链不完整。  
  文件：[dispatch/M4/A2/tools/materialize_rev3_snapshot.py:42](F:/codist/dispatch/M4/A2/tools/materialize_rev3_snapshot.py:42)。

- 未锁住以下对抗：损坏账本时派工/收口必须拒绝；同 revision 不同 hash 必须拒绝；已注册旧 revision 缺正文时必须 `E_IMPACT_EVIDENCE`；无事件引用的物化正文被篡改后必须拒绝；回滚指向未注册 revision 必须拒绝。

- 生效点前的 `prd_revision scan` 仍按旧的版本号 stale 口径；这与代码注释及现有设计一致，未发现自相矛盾。12 张存量图逐张核对：不升版仍豁免，升版后不再豁免。`grant_allows(task=None)` 对图纸注册会退回 drawing scope，未发现“永远不可放行”。

P0=5 P1=1 P2=3