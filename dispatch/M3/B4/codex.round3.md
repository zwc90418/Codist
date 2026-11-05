**暂不能交督导验收：P0=0，P1=1，P2=1。** 原指定复现已修，但环判定仍有漏检；说明残留已修。全程未修改文件、未写账本。

| 分级 | 文件:行 | 结论 |
|---|---|---|
| P1-5 | [drawing_graph.py:546](/F:/codist/src/codist/drawing_graph.py:546) | **指定复现已修**。`CrossDrawingSkipTest` 4 项通过；原复现两图均报 `E_DEPEND_SKIPPED`。内存验证多跳、第三图承接、跨图改指自环均能拒绝。 |
| P1 | [drawing_graph.py:352](/F:/codist/src/codist/drawing_graph.py:352)、[drawing_graph.py:534](/F:/codist/src/codist/drawing_graph.py:534) | **新发现，P1-5 尚未完全修复**。DFS 不枚举全部环；先发现外图内部环后，可能漏列经过本图的另一个环。随后 `mine` 过滤丢掉唯一已列出的环，本图的两个检查均返回 `[]`。另一张图会报错，但单独校验本图仍漏检。 |
| P2 | [drawing_graph.py:526](/F:/codist/src/codist/drawing_graph.py:526) | **新发现**。`raw_labels` 不是原始图全部环的集合，且 `moved` 记录的是节点。原本就存在、但原始 DFS 没列出的环，会被误报为“改指后依赖成环”。因此“只报改指引入的环”尚不成立。 |
| P2／说明残留 | [drawing.py:1255](/F:/codist/src/codist/drawing.py:1255)、[DRAWING-CODES.md:263](/F:/codist/docs/DRAWING-CODES.md:263)、[drawing_registry.py:118](/F:/codist/src/codist/drawing_registry.py:118) | **已修**。指定三处已无旧 enrichment／“任何一步失败都不动”的承诺，说明与对应实现一致。 |

原始环仍有门禁：普通跨图原始环实测报 `E_DEPENDS_CYCLE`，skip 检查不追加报告。但原始本图环会被 `check_graph` 和 `check_cross_dependency` 各报一次；改指自环也会被直接检查与最终找环各报一次，不能声称完全没有重复报告。

两份测试断言属于**契约扩展，没有放宽**：[test_check_registry.py:222](/F:/codist/tests/test_check_registry.py:222) 的事件数不变断言仅新增注释；[test_drawing_contract.py:134](/F:/codist/tests/test_drawing_contract.py:134) 仍严格比较完整键集，并新增 milestone 值相等断言。内存核验严格键集通过；真实旧正文回退得到 `M3`；拦截全部写入后重复 `_commit` 两次，append 调用为 **0**。未运行这两份文件中需要临时目录的持久化测试。

下面只读脚本可复现新增 P1、P2，不创建文件：

```powershell
$env:PYTHONPATH='F:\codist\src'
$env:PYTHONIOENCODING='utf-8'
$py='F:\_df_agent_home\dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
@'
from codist.drawing_graph import (
    check_cross_dependency, check_skipped_dependency,
)

def block(d, deps):
    return {"drawing_id": d, "tasks": [
        {"task_id": t, "depends_on": ds} for t, ds in deps.items()
    ]}

def check(b, others, skips):
    raw, effective = [], []
    check_cross_dependency(b, raw, others)
    check_skipped_dependency(b, effective, skips, others)
    print("raw:", raw, "effective:", effective)

# P1：实际环 A/T01 → B/T02 → A/T01 被漏列。
# DFS 只列出 A/T01 → A/T02 → A/T01，随后因不含 B 而过滤。
a = block("DRW-0001", {
    "T01": ["T03", "DRW-0002/T01"],
    "T02": ["T04"], "T03": [], "T04": [],
})
b = block("DRW-0002", {"T01": ["DRW-0001/T03"]})
skips = {
    "DRW-0001/T03": {"kind": "superseded", "superseded_by": "T02"},
    "DRW-0001/T04": {"kind": "superseded", "superseded_by": "T01"},
}
check(b, {"DRW-0001": a}, skips)  # 实测 raw: [] effective: []

# P2：T01 → T03 → T04 → T01 原本就存在，却被报为改指环。
a = block("DRW-0001", {
    "T01": ["T02", "T03"], "T02": ["T04"],
    "T03": ["T04"], "T04": ["T01"],
})
check(a, {}, {
    "DRW-0001/T02": {"kind": "superseded", "superseded_by": "T03"},
})
# 实测：raw 报 E_DEPENDS_CYCLE；
# effective 又把原有 T01→T03→T04→T01 报为 E_DEPEND_SKIPPED。
'@ | & $py -B -
```

下一步应修正 [drawing_graph.py:530](/F:/codist/src/codist/drawing_graph.py:530) 的环归属判定：可用强连通分量识别本图是否参与环，并按环的实际边判断是否由改指新增，避免依赖 DFS 环标签差集。

**是否可交督导验收：否（P0=0／P1=1，未达到 P0=0／P1=0）。**