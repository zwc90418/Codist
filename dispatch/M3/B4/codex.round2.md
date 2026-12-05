**暂不能交督导验收：上一轮 9 项中，7 项已修、2 项部分修；另发现 1 项 P2 文档不一致。P0：无。**

未修改文件或账本。测试执行 150 项，62 项通过，88 项因沙箱无法创建临时目录而报错；持久化恢复测试不能声称已实跑通过。以下结论结合代码检查与纯内存复现。

| 分级／原编号 | 结论 | 文件:行及核验结果 |
|---|---|---|
| P1-1 | **已修** | [drawing.py:1233](/F:/codist/src/codist/drawing.py:1233)：scope amend 调用冻结门。原删除已受理 T02 的复现现返回 `E_REVISION_DROPS_ACCEPTED`。 |
| P1-2 | **已修** | [drawing_registry.py:169](/F:/codist/src/codist/drawing_registry.py:169)、[drawing.py:1023](/F:/codist/src/codist/drawing.py:1023)：篡改 registry.scope/milestone 不影响结果；旧正文回退有效；重复提交分支不再 append。 |
| P1-3 | **已修** | [drawing.py:934](/F:/codist/src/codist/drawing.py:934)：拦截写入运行普通 full check，实际传入 `reason="scope"` 及完整 removed_refs。 |
| P1-4 | **已修** | [plan_model.py:145](/F:/codist/src/codist/plan_model.py:145)：`superseded → deferred → resumed` 被拒绝。 |
| P1-5 | **部分修** | [drawing_graph.py:523](/F:/codist/src/codist/drawing_graph.py:523)：多跳、终点 skip、自环和本图环已处理，**跨图改指成环仍漏检**，详见 B。 |
| P1-6 | **已修** | [plan_model.py:238](/F:/codist/src/codist/plan_model.py:238)：skipped 节点不再输出，也不再因输出而加入 satisfied。 |
| P2-1 | **已修** | [drawing_schema.py:842](/F:/codist/src/codist/drawing_schema.py:842)：空差集虚报 removed_refs 现返回 `E_AMEND_OUT_OF_SCOPE`。 |
| P2-2 | **已修** | [build-fixtures.py:148](/F:/codist/dispatch/M3/B4/build-fixtures.py:148)：前序补齐；现有夹具完整校验 findings 为空，拦截提交后的 full CLI 返回 0。 |
| P2-3 | **部分修** | [drawing.py:1284](/F:/codist/src/codist/drawing.py:1284)：内部说明与两个 replace 故障测试已补；但 [drawing.py:1255](/F:/codist/src/codist/drawing.py:1255) 的公共入口仍声称“任何一步失败……账本都不动”，说明仍自相矛盾。 |

**P1-5 剩余问题：跨图环被放行。**  
`_retargeted_graph` 只建立本图节点的出边，没有合入 `cross_drawings` 的出边。复现中，A/T01 依赖 B/T01，后者被 B/T02 替代，而 B/T02 又依赖 A/T01。两张图检查均返回 `[]`，调度返回 `[]`，依赖链无法推进。应对所有相关图的有效依赖统一改指后检测环。

**P2／新发现：§8.18 与实现不一致。**  
[DRAWING-CODES.md:263](/F:/codist/docs/DRAWING-CODES.md:263) 仍写“旧事件缺 milestone 时 fail-closed，重复 check 追加 enrichment”；实际会先读取哈希匹配的正文／归档，且不追加 enrichment。[drawing_registry.py:118](/F:/codist/src/codist/drawing_registry.py:118) 也保留旧说明。scope 从 traces 反推、普通升版写范围记录的叙述则与实现一致。

其他重点核验：

- DRW-0012 rev1 的事件没有 milestone，实际仍读得 `M3`。内存模拟归档回退也得 `M3`；正文哈希不匹配或两处正文均缺失时返回 `None`。
- 拦截全部写入后，对真实 DRW-0012 连续调用 `_commit` 两次，`Ledger.append` 调用次数为 **0**。这证明已注册哈希的重复校验不补事件；**full check 本身仍是写入口**，不能当成通用只读命令。
- [test_check_registry.py:222](/F:/codist/tests/test_check_registry.py:222) 的 `+0` 断言诚实：相对 HEAD 只新增注释，断言未放宽，构造的旧事件仍不含 milestone。
- [test_drawing_contract.py:134](/F:/codist/tests/test_drawing_contract.py:134) 仍严格比较完整键集，并新增 milestone 值相等断言；这是明确的契约扩展，不是放宽断言。账本仍兼容不含该可选字段的旧事件。
- 两项已知不变项不重复报新问题，也未修改。

只读复现公共前置：

```powershell
$py='F:\_df_agent_home\dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
$env:PYTHONPATH='F:\codist\src'
$env:PYTHONIOENCODING='utf-8'
$env:PYTHONDONTWRITEBYTECODE='1'
```

**A：九项对应测试**（仅使用临时根；当前沙箱会阻止需要临时目录的测试）：

```powershell
& $py -B -m unittest tests.test_scope_change_log tests.test_drawing_amend tests.test_skip_resume tests.test_multi_drawing tests.test_task_freeze tests.test_check_registry tests.test_drawing_contract tests.test_change_dependency_e2e tests.test_ledger_core_closure
```

**B：剩余跨图环，纯内存复现**：

```powershell
@'
from codist.drawing_graph import check_cross_dependency, check_skipped_dependency
from codist.plan_model import ready_tasks

a = {'drawing_id':'DRW-0001', 'tasks':[
    {'task_id':'T01', 'depends_on':['DRW-0002/T01']}]}
b = {'drawing_id':'DRW-0002', 'tasks':[
    {'task_id':'T01', 'depends_on':[]},
    {'task_id':'T02', 'depends_on':['DRW-0001/T01']}]}
skips = {'DRW-0002/T01': {
    'kind':'superseded', 'superseded_by':'T02'}}

for block, others in [(a, {'DRW-0002':b}), (b, {'DRW-0001':a})]:
    findings = []
    check_cross_dependency(block, findings, others)
    check_skipped_dependency(block, findings, skips, others)
    print(block['drawing_id'], findings)
print('ready:', ready_tasks(
    {'DRW-0001':a, 'DRW-0002':b}, set(), skips=skips))
'@ | & $py -B -
```

实测输出：两次 findings 均为 `[]`，`ready: []`；应报 `E_DEPEND_SKIPPED`。

**C：旧 milestone、重复校验不追加事件、静态正例**（所有提交写入均被拦截）：

```powershell
@'
from pathlib import Path
from contextlib import ExitStack
from unittest import mock
from codist import drawing
from codist.drawing_registry import prior_revision
from codist.ledger_store import Ledger

events = Ledger('.').verified_events()
print('milestone:', prior_revision(
    '.', 'DRW-0012', 1, events=events)['milestone'])
block = drawing.read_document('drawings/DRW-0012.md')[0]
with ExitStack() as stack:
    for name in ('write_artifact', 'append_registry', 'write_owners'):
        stack.enter_context(mock.patch.object(drawing, name))
    append = stack.enter_context(mock.patch.object(
        Ledger, 'append', side_effect=AssertionError('unexpected append')))
    for _ in range(2):
        drawing._commit('.', block, events=events, locked=True)
    print('append calls:', append.call_count)

root = Path('tests/fixtures/skip-resume')
block = drawing.read_document(root/'drawings/DRW-9007.md')[0]
print('fixture full:', drawing._full_findings(
    block, root, Ledger(root).verified_events()))
'@ | & $py -B -
```

实测输出：`M3`、`0`、`[]`。

**D：说明残留与断言变更**：

```powershell
rg -n 'enrichment|任何一步失败|提交前失败|替换阶段失败' docs/DRAWING-CODES.md src/codist/drawing_registry.py src/codist/drawing.py
git diff -- tests/test_check_registry.py tests/test_drawing_contract.py
```

**是否可交督导验收：否；先补跨图改指环检测并统一上述说明，再在允许临时目录写入的环境补齐持久化恢复测试证据。**