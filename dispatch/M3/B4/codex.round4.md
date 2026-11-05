**本轮结论：P0=0／P1=0／P2=1。两段指定复现已修；仍有一处自环重复报告。** 全程只读，未修改文件或账本。

| 分级 | 文件:行 | 结论 |
|---|---|---|
| 原 P1，已修 | [drawing_graph.py:540](/F:/codist/src/codist/drawing_graph.py:540) | 第 3 轮复现从 A、B 两边检查，均恰好报一次 `E_DEPEND_SKIPPED`。 |
| 原 P2，已修 | [drawing_graph.py:532](/F:/codist/src/codist/drawing_graph.py:532) | 按实际新增边判断；原复现仅 `check_graph` 报 `E_DEPENDS_CYCLE`，cross、skip 均为空。 |
| **P2，残留** | [drawing_graph.py:547](/F:/codist/src/codist/drawing_graph.py:547) | 自环去重仅覆盖单节点分量。若新增自环落在已有多节点 SCC 内，逐依赖检查报一次，SCC 又报一次；实际上没有新增非自环。 |

`CrossDrawingSkipTest` **6/6 通过**；Tarjan 与独立可达性算法的三节点全部 **512 种有向图**对照一致。多跳、第三图承接、原始边与改指边混合均通过；仅承接链经过、但不参与最终环的图不会误报。

报告次数按“单次检查本图、单个环或分量”计：

| 形态 | `check_graph` | cross | skip |
|---|---:|---:|---:|
| 原始本图简单环 | 1 | 0 | 0 |
| 原始跨图简单环 | 0 | 1 | 0 |
| 新增多节点改指 SCC | 0 | 0 | 1 |
| 独立改指自环 | 0 | 0 | 1 |
| 原始本图环＋仅新增自环 | 1 | 0 | **2，重复** |

SCC 按分量报告，不逐条枚举简单环。新增自环与另一个新增非自环同时存在时，报两次合理，修复去重时应保留这一区别。

以下只读复现打印 `[graph, cross, skip]`，仅显示本轮关注的错误码：

```powershell
$env:PYTHONPATH='F:\codist\src'
$env:PYTHONIOENCODING='utf-8'
@'
from codist.drawing_graph import (
    check_graph, check_cross_dependency, check_skipped_dependency,
)

A, B = "DRW-0001", "DRW-0002"

def block(d, deps):
    return {"drawing_id": d, "tasks": [
        {"task_id": t, "depends_on": ds} for t, ds in deps.items()
    ]}

def skip(target):
    return {"kind": "superseded", "superseded_by": target}

def check(label, b, others, skips):
    g, c, s = [], [], []
    check_graph(b, g)
    check_cross_dependency(b, c, others)
    check_skipped_dependency(b, s, skips, others)
    wanted = {"E_DEPENDS_CYCLE", "E_DEPEND_SKIPPED"}
    print(label, [[x["code"] for x in fs if x["code"] in wanted]
                  for fs in (g, c, s)])

a = block(A, {
    "T01": ["T03", B+"/T01"], "T02": ["T04"],
    "T03": [], "T04": [],
})
b = block(B, {"T01": [A+"/T03"]})
s = {A+"/T03": skip("T02"), A+"/T04": skip("T01")}
check("old-P1-A", a, {B: b}, s)
check("old-P1-B", b, {A: a}, s)

a = block(A, {
    "T01": ["T02", "T03"], "T02": ["T04"],
    "T03": ["T04"], "T04": ["T01"],
})
check("old-P2", a, {}, {A+"/T02": skip("T03")})

a = block(A, {
    "T01": ["T02", "T03"], "T02": ["T01"], "T03": [],
})
check("duplicate-self", a, {}, {A+"/T03": skip("T01")})
'@ | & 'F:\_df_agent_home\dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe' -B -
```

实测：

```text
old-P1-A [[], [], ['E_DEPEND_SKIPPED']]
old-P1-B [[], [], ['E_DEPEND_SKIPPED']]
old-P2 [['E_DEPENDS_CYCLE'], [], []]
duplicate-self [['E_DEPENDS_CYCLE'], [], ['E_DEPEND_SKIPPED', 'E_DEPEND_SKIPPED']]
```

另需限定：原始跨图检查在 [drawing_graph.py:413](/F:/codist/src/codist/drawing_graph.py:413) 仍用旧 DFS。若注入本身已有原始内部环的外图，仍可能漏列经过本图的跨图环；这属于既有异常输入局限，不计作本轮 SCC 回归。

**是否可交督导验收：可以，本轮限定范围达到 P0=0／P1=0，附上述 P2 去重残留。**