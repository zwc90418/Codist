# T02 正式复审新 P1 独立调查：恢复边界三项

你是只读调查 worker。不要修改仓库、账本、注册表、图纸、评审报告或运行状态；只把完整报告写到 `dispatch/M10/investigation-t02-r5-p1.md`。中文，结论先行，附 file:line 与可复核事实；可仅在仓外临时目录动态复现。

## 背景

- T02 五文件累计实现已通过前序多轮评审；最新官方收尾轮 `D-b5931b9e0fe749508c53d87b0476b742` 的门禁与 35 项聚焦回归全绿，但宿主正式 @1 报告 `reviews/D-b5931b9e0fe749508c53d87b0476b742.json` 结论 fail。
- 新 P1：
  1. F-01：终态批准后，`_terminal_proposals` 可能把区间内唯一的独立 repair 提案当终态提案删除，导致未裁决阻塞消失。
  2. F-02：裁决端支持无时区历史事件，但冷启动 `supervisor.py → supervisor_adhoc._events_up_to` 直接比较无时区/带时区 datetime，触发 TypeError。
  3. F-03：恢复端固定默认 `run/inbox`，自定义 `inbox_dir` 的合法暂停派工无法恢复，重建 `InflightMeta` 也丢目录。
- F-04/F-05 P2 为督导已披露的未声明接线范围，不是本次代码问题。
- T02 冻结五文件：`supervisor_resume.py`、`supervisor_wake.py`、`supervisor_authority.py`、`supervisor.py`、`tests/test_supervisor_resume.py`。当前累计 bundle `0e664055…`、diff `10eeebe0…` 已正式评审通过。

## 必读

- `reviews/D-b5931b9e0fe749508c53d87b0476b742.json`
- `reviews/DRW-0059.T02.cumulative-r2.json`
- `dispatch/DRW-0059/T02/task_guidance.md`
- `src/codist/supervisor_resume.py`
- `src/codist/supervisor.py`
- `src/codist/supervisor_authority.py`
- `src/codist/supervisor_wake.py`
- `src/codist/supervisor_adhoc.py`
- `src/codist/supervisor_loop.py`
- `tests/test_supervisor_resume.py`
- `tests/test_supervisor_authority.py`
- `tests/test_supervisor_wake.py`

## 调查任务

1. 逐条动态复现 F-01/F-02/F-03，判定真伪；若为误报，给出可执行反例与评审口径修正建议。
2. 对每条给出最小修复与写集归属：A=仅 T02 冻结五文件内；B=须改 `supervisor_adhoc.py` 或其它写集外模块；C=需改图纸/契约；D=不修及理由。
3. 重点检查 F-02 的修复是否必须越出 T02：能否在 `supervisor_resume.py` 内统一时间投影，或必须改 `supervisor_adhoc._events_up_to`？评估旧门行为与历史事件兼容。
4. 检查三条 P1 是否同根、修复是否互相影响、是否还有第四个同类恢复边界；给出有界结论，不再无限扩展。
5. 给出精确测试矩阵与行数预算：`supervisor_resume.py` 317 行、`supervisor_wake.py`/`supervisor.py`/`supervisor_authority.py` 均 400 行硬顶；测试文件无 400 行限制。若需越界，说明最小新增文件/图纸 repair 路径。
6. 评估对当前累计 bundle 的影响：修复后必须重新生成累计 diff/bundle 并正式 @2 复审，不能只做 delta 后受理。
7. 给出 go/no-go 与推荐顺序；若需操作员决策，明确卡在哪个对象/规则。

## 输出格式

- `结论`
- `逐项事实链与动态复现`
- `写集归属表`
- `最小修复设计`
- `测试矩阵与行数`
- `累计评审影响`
- `go/no-go 与下一步`
