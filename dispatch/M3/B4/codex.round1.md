**暂不能交督导验收：发现 6 项 P1、3 项 P2。** 未修改文件或账本。

以下复现均只读；内存测试用 `unittest` 断言，不调用实际落盘入口。先设置公共前置：

```powershell
$py='F:\_df_agent_home\dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
$env:PYTHONPATH='F:\codist\src'
$env:PYTHONIOENCODING='utf-8'
$probe=@'
import unittest, copy
from pathlib import Path
from unittest import mock
from codist import drawing, drawing_registry as registry
from codist.ledger_store import Ledger
from codist.drawing_schema import scope_delta
from codist.drawing_graph import check_cross_dependency, check_skipped_dependency
from codist.plan_model import fold_skips, ready_tasks
from tests import change_support as support
from tests.test_skip_resume import skipped, resumed
T=unittest.TestCase()
root=Path('tests/fixtures/scope-change/bad-missing')
b=drawing.read_document(root/'drawings/DRW-9004.md')[0]
events=Ledger(root).verified_events()
b['scope_change']={'removed_refs':[dict(ref=x,to='DRW-9003',approved_by='operator',at='2026-11-05') for x in ['REQ-02','AC-02']]}
support.resign(b)
'@
```

**P0：无。**

**P1**

1. **scope amend 绕过任务冻结。**  
   [drawing.py:1202](/F:/codist/src/codist/drawing.py:1202) 只调用 `scope_delta`，没有调用 `accepted_freeze`；后者又只检查候选稿中仍存在的任务。因此删除已受理 T02、同时移出其 scope 并补齐去向，完整 `amend_findings` 返回 `[]`。冻结任务的 traces、expected、evidence 也缺少这道保护。  
   **建议：** 两种 amend 理由共用冻结门，scope 检查还应依据上一版冻结任务的引用判定。

   ```powershell
   & $py -B -c ($probe+"`nevents.append({'type':'task.accepted','payload':{'drawing_id':'DRW-9004','task_id':'T02'}}); f,_=drawing.amend_findings(b,reason='scope',of=1,root=root,events=events); T.assertIn('E_REVISION_DROPS_ACCEPTED',[x['code'] for x in f])")
   ```
   实测断言失败：findings 为空。

2. **“可信上一版”的 scope/milestone 实际来自未经核验的 registry。**  
   [drawing_registry.py:169](/F:/codist/src/codist/drawing_registry.py:169) 核验了产物字节，却直接信任 registry 的两个附加字段。仅修改内存中的 registry.scope，就能让无去向的缩减绕过差集门。另一个实际后果是：现有 `DRW-0012 rev1` 条目没有 milestone，读取结果为 `None`，repair 会被永久挡在该比较上；同哈希重放也不会补齐旧条目。  
   **建议：** 从经账本 hash 核验的原始机器块或历史快照取得这些字段，并提供旧索引的确定性重建路径。

   ```powershell
   & $py -B -c ($probe+"`nrows=registry.load_registry(root); rows[0]['scope']=copy.deepcopy(b['scope']); mock.patch.object(registry,'load_registry',return_value=rows).start(); b.pop('scope_change'); T.assertTrue(drawing.revision_delta(root,b,events))")
   ```
   实测断言失败：缩减未产生任何 finding。

3. **普通 full check 可以变更 scope，却丢失事件中的范围记录。**  
   [drawing.py:1096](/F:/codist/src/codist/drawing.py:1096) 丢弃 `scope_delta` 返回值；[drawing.py:992](/F:/codist/src/codist/drawing.py:992) 的 `_commit` 构造 payload 时不传范围记录。合法缩减能通过全部检查，但事件没有 `scope_change`，违反 REQ-35“每次变更留记录”。  
   **建议：** 普通升版同样传递并持久化差集记录，或者明确拒绝通过普通 check 完成 scope 变更。

   ```powershell
   & $py -B -c ($probe+"`nT.assertEqual(drawing.revision_delta(root,b,events)+drawing._full_findings(b,root,events),[]); T.assertIn('scope_change',drawing._validated_payload(b,'0'*64))")
   ```
   实测完整检查通过，第二个断言失败。

4. **superseded 可以通过再次 skip 为 deferred 后复活。**  
   [plan_model.py:148](/F:/codist/src/codist/plan_model.py:148) 无条件覆盖既有 skip 记录。`superseded → deferred → resumed` 返回空 skip 表，绕过永久终态约束。  
   **建议：** 在统一状态转移中禁止覆盖 superseded 终态，补三事件序列测试。

   ```powershell
   & $py -B -c ($probe+"`ne=[skipped('DRW-0004','T02',kind='superseded',superseded_by='T07'),skipped('DRW-0004','T02',kind='deferred'),resumed('DRW-0004','T02')]; T.assertRaises(ValueError,fold_skips,e,'DRW-0004')")
   ```
   实测未抛异常。

5. **替代后的有效依赖没有重新检查 skipped 状态和环。**  
   [drawing_graph.py:478](/F:/codist/src/codist/drawing_graph.py:478) 只检查第一跳承接任务是否存在。承接任务仍为 deferred 时放行；T02 原先依赖 T01、T01 被 T02 取代时，也放过改指后的自环。图检查与调度使用了不同的依赖。  
   **建议：** 共用完整替代链解析；对最终目标检查存在性、skip 状态，并在改指后的图上检查环。

   ```powershell
   & $py -B -c ($probe+"`ng={'drawing_id':'DRW-0004','tasks':[{'task_id':'T01','depends_on':[]},{'task_id':'T02','depends_on':['T01']}]}; k=fold_skips([skipped('DRW-0004','T01',kind='superseded',superseded_by='T02')]); f=[]; check_cross_dependency(g,f,{}); check_skipped_dependency(g,f,k,{}); T.assertTrue(f)")
   ```
   实测 findings 为空，改指后的 T02 自环未被拒绝。

6. **ready_tasks 会把尚未 resume 的 skipped 任务列为就绪。**  
   [plan_model.py:228](/F:/codist/src/codist/plan_model.py:228) 只跳过已输出节点，没有排除 skip 表中的任务；随后还把它加入 `satisfied`，可能继续放行下游。  
   **建议：** 排除 deferred/superseded 节点，不能以输出 skipped 节点的方式满足依赖。

   ```powershell
   & $py -B -c ($probe+"`nT.assertEqual(ready_tasks({'DRW-0004':{'tasks':[{'task_id':'T01','depends_on':[]}]}},set(),skips={'DRW-0004/T01':{'kind':'deferred'}}),[])")
   ```
   实测返回 `[('DRW-0004', 'T01')]`。

**P2**

1. **没有移出条目时，虚报 removed_refs 不被检查。**  
   [drawing_schema.py:804](/F:/codist/src/codist/drawing_schema.py:804) 提前返回，跳过“记录必须属于本次差集”的校验。纯增加或 scope 不变时，可以携带虚假移出记录。  
   **建议：** 空差集也核对 `removed_refs`，禁止多报条目。

   ```powershell
   & $py -B -c ($probe+"`nf=[]; scope_delta(b,b,[],f); T.assertTrue(f)")
   ```
   实测 findings 为空。

2. **skip-resume 正例夹具本身非法。**  
   [build-fixtures.py:148](/F:/codist/dispatch/M3/B4/build-fixtures.py:148) resume 了从未 skipped 的 T01，导致正例根被拒绝。  
   **建议：** 为 T01 补合法 deferred 前序，或删除这条无前序 resume；增加该静态正例的入口验证。

   ```powershell
   & $py -B -m codist.drawing check --stage list tests/fixtures/skip-resume/drawings/DRW-9007.md --root tests/fixtures/skip-resume --json
   ```
   实测：`E_DEPEND_SKIPPED`，指出 T01 没有可复活记录。

3. **原子性测试没有覆盖真正的替换失败，说明超过证据。**  
   [test_drawing_amend.py:169](/F:/codist/tests/test_drawing_amend.py:169) 注入的是序列化失败及 append 调用前失败，没有覆盖两个 `os.replace`。[drawing.py:1223](/F:/codist/src/codist/drawing.py:1223) 却声称任何一步失败都不动账本。实际上事件先写，替换失败后事件仍在。  
   **建议：** 区分“提交前不变”与“提交后可重放恢复”；补两个替换点、临时文件写入点及重跑恢复测试。

   ```powershell
   rg -n 'patch.object|os.replace|任何一步失败' tests/test_drawing_amend.py src/codist/drawing.py
   ```
   内存故障注入已确认：首次替换失败时 append 已调用，两份临时文件执行清理；同稿重跑的校验能通过。**没有据此认定不可恢复，但现有测试不足以证明完整恢复。**

其余核对结果：

- 77 项可只读执行的测试通过，包括冻结五类改动、跨图基本判定、码表逐行投影及部分契约/产物闭包回归。完整入口测试因沙箱禁止创建临时目录而受阻，不能声称全套复验通过。
- 冻结集合包含要求的四类事件；`--of == revision-1`、repair 新增任务类别、repair 不写事件 `scope_change` 的实现符合要求。`load_cross_drawings` 读取内容经过账本 hash 核验。
- 能力基线差集恰好是收据列出的 **五个码 + amend + --of**，清单完整正确，不重复报已知红灯。
- `task.resumed` 加入闭集的既有断言调整合理；收据明确保留人工签字，未冒充人工 AC 已通过。
- wiring 的退出码不一致应由施工会话提交差异说明，**督导按注册图纸变更流程处理**；不能要求施工会话越权修改 `drawings/**`，也不应改变全局拒绝退出码来迁就图纸。

**总评：先修复上述 P1，并补持久化故障恢复证据，再交督导验收。**