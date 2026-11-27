
## 10.14 2026-11-28 02:07 DRW-0028/T02 第 2 轮：还是同一条 P1；按规矩停手，独立调查后改「结构性重做」

- `D-b1ccbac47f64`（1209 s）：第 1 轮那条 P1（`F-01`）真修好了，红→绿两证齐全（`07-C-05.red.out` / `08-C-05.out`），
  四门 + `arch check` + 47/47 回归全绿、写集零越界、禁改快照零变更；但第 3 次自审**又冒出**一条新 P1 `F-11`
  （`line.split(" #", 1)[0]` 把引号里的 ` #` 也当注释，同行后面的真实禁写字段被一起截掉漏检），
  8 条开放 P2 也全在同一层。两轮 6 次自审的序列是 `F-01` → 同源变形 → `F-11`：这是结构问题，不是疏忽。
- 按规矩停手（同任务 2 轮上限已用尽），派独立 agy 调查（`gemini-4-carbon`、`effort=high`、`plan/sandbox` 只读，
  brief `run/investigations/t02_denylist_brief.md`，报告 `run/investigations/agy_t02_denylist.report.md`，966 s / 68 641 输出 token）。
- 我对着源码复核了它的三个关键判断，全部成立：
  1. 判据极性反了：`validate_task_guidance` 是**白名单**（正文出现字段名即拒，收敛后零复发），
     `_check_custom_prompt_denylist` 却是**黑名单**（三套正则「认出这是声明」才校验，认不出就当散文放行 → fail-open）；
  2. 两趟异构解析互相污染：全文盲搜 `{` 挖空（注释里的 JSON 示例提前炸、块列表项被抹成 `- `）+ 逐行 `split(" #")` 猜注释；
  3. 生产端只会写单行 JSON（`worker_prompt.render_worker_prompt` 的 `Route:`/`L1:`/`L2:`/`Authority:` 全是单行 JSON），
     现有 5 处「YAML 块列表/行内数组/跨行 JSON/裸 `denylist:` 散文」正对照**零生产消费者**，是自审拉锯的产物。
- 复核到的新事实（写下来免得下一轮又丢）：`_check_custom_prompt_denylist` 全域只有 1 个调用点（L353，自定义派工），
  自动派发路径根本不走它——所以收紧接受域不会影响常规派工。
- 处置：第 3 轮按**结构性重做**派（不是再补特判）：单语法白名单（唯一接受「`L1:`/`Authority:` 段头 + 整行
  `json.loads` 一次解析的 JSON 对象」，其余含字段名的行一律拒）+ 零跨行状态 + 顺手 0 行收口 `F-02`
  + 5 处历史正对照迁为负例 + 终态 ≤395 行。guidance `cbea4475…`。
- 记账：`F-03`/`F-04`（分句正则）、`F-05`（涉写集外 `dispatch.py`）、`F-06`（回滚句柄）明确交 P2 债，本轮不碰。
