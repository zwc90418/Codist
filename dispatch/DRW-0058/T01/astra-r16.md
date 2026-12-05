verdict: fail  
counts: P0=0, P1=0, P2=1, P3=0

R15 的 **4 条 P2 和 2 条 P3 原反例均已闭环**。七文件内另有 1 条 P2：直接调用双栏判定接口时，缺键依据仍能让纯绿任务显示为「历史受理通过」。账本到收口报告的常规路径不受此问题影响。

**剩余 P2：双栏接口未校验直接传入的依据。** `src/codist/closure_policy.py:347` 复制 `task_bases` 后只核对 `policy_id`；`src/codist/closure_policy.py:364` 则按任务键是否存在来标记受理。以 T13 的纯绿证据为例，若直接传入 `task_bases={"DRW-0023/T13": {"policy_id": "legacy@1"}}`，该任务没有 L1 缺口，历史行就会得到 `accepted=True, basis_pinned=True, ok=True`。常规入口 `src/codist/closure.py:1221` 先调用提取器，已挡住这个反例。建议双栏入口也复用六键校验，保留合法的历史无依据值 `None`，并补一条**不经过提取器**的纯绿回归断言。

**R15 逐项复核**

| 项目 | 状态 | 源码与断言 |
|---|---|---|
| P2-1 畸形依据入表 | 已闭环（提取路径） | `src/codist/closure_policy.py:247` 在赋值前校验六键；`tests/test_m10_gate_consistency.py:583` 核对完整提取表，`:620` 核对纯绿 T13 属于 `unaccepted_tasks`。 |
| P2-2 畸形坐标 | 已闭环 | `src/codist/closure_policy.py:200` 起使用完整正则匹配，不修剪空白；`tests/test_m10_gate_consistency.py:577` 覆盖 `T14 ` 和 `DRW-0023/..`，两者均不入表。 |
| P2-3 受损红绿配对 | 已闭环 | `src/codist/closure_policy.py:290` 先核红步，`:295` 再核配对绿步；`tests/test_m10_gate_consistency.py:799` 分别损坏红、绿记录，断言两栏均有缺口且均未授予翻转。 |
| P2-4 缺失执行记录 | 已闭环 | `src/codist/closure_policy.py:273` 和 `:290` 均要求实际存在干净的整数零退出记录；`tests/test_m10_gate_consistency.py:815` 以 `None`、`{}` 直调历史依据与同命令配对两条路径，均断言缺口。 |
| P3-1 每图重复哈希 | 已闭环 | `src/codist/closure.py:201` 在任务循环前计算 `block_hash`，`:227` 复用。 |
| P3-2 旧摘要核对 | 已闭环 | `tests/test_m10_gate_consistency.py:510` 核对旧摘要计算值，`:518` 将其作为事件摘要传入真实 `_public` 入口，断言匹配且依据为 `legacy`。 |

七文件行数按题给顺序为 `400 / 605 / 1106 / 719 / 922 / 1503 / 926`。除上述 P2 外，未发现其他 P0–P3。本次仅做只读静态复核，未修改文件，未运行测试套件。