# DRW-0065 rev1 dry run

drawing_id: DRW-0065
revision: 1
drawing_hash: 41c80c68e8203e8ddb1ece770079edfbbd42c131f077384264a336bebd6d0994
at: 2026-12-06T07:25:25-05:00
review: not_applicable

## task_boundaries

- {"depends_on": [], "must_not": ["保持 DRW-0064/T01 冻结", "不碰禁止写集"], "task_id": "T01", "title": "普通 claims target 归一化与非法形态拒绝"}

## criteria_map

- {"ac_refs": ["AC-238"], "expected": ["C-01..C-03/C-09 先红", "C-04..C-08/C-10 后绿", "C-07 与 AC-238/c4 命令逐字一致"], "task_id": "T01"}

## gaps

1. 指定工作区及 drawings/DRW-0065.md 的绝对路径均返回“拒绝访问”。未能读取图纸，也无法确定并读取其真实 PRD/ARCH pin，注册前干跑未完成。
2. T01 的范围、任务与步骤、依赖、允许写集、禁止写集、DRW-0064/T01 冻结边界、自移交条件和关图停点均待图纸核实。
3. AC-238/c1 至 c5 的逐项覆盖、C-01..C-10 的红绿顺序，以及 C-07 与 c4 的命令是否逐字一致，均未核实。下列任务边界和验收预期仅来自请求。
