
## 10.16 2026-11-28 02:42 DRW-0038 验收被两件督导自己的事绊住（红证行形状 + 绿色门重跑的瞬时启动失败）

- **第一件（已修）**：worker 的 `report.md` 把红证据写成 `run/workers/<run>/01-C-01.out`（仓库根风格），
  另一张汇总表用裸文件名 `01-C-01.out`；契约要求证据格是 `run/*.out` 且落在本任务目录下，
  于是验收报 `malformed report.md red evidence row for C-01`。处置：把该证据镜像到
  `dispatch/DRW-0038/T01/run/01-C-01.out` 并**保留原始 mtime**（18:37:28，早于实现改动 18:37:41），
  两处行内路径统一，再用验收自己的 `_parse_red_records` / `_verify_red_evidence` 预演通过后重跑督导：
  `supervisor.gate.red_verified` 落 ops。
- **根因之一是我的模板漏项**：DRW-0038 的 guidance 没抄「红证据严格六列、证据格只写 `run/<name>.out`」那条写入规范
  （T02 那版有）。**调度模板必须自带这一条**，否则每张新图都要靠 worker 猜 → 记进收口轮的模板修复。
- **第二件（未修，记债）**：红证过后验收继续**重跑绿色门**（`supervisor_wake._advance` 第 307 行
  `process_tree.run_registered_gate`），C-02 这次实际退出 `1`：单测
  `test_offline_adapter_contract_custom_cli_and_process_tree` 报
  `(False,'failed','process_launch_failed') != (False,'timed_out','process_timeout')`。
  实测：单跑该用例 3/3 通过、整模块连跑 2/2 通过 —— 是 **Windows 上进程启动的瞬时失败**被当成了断言失败，
  而不是我们改动造成的。缺陷：绿色门重跑没有「启动失败」与「断言失败」的区分，也没有有界重试，
  一次瞬时抖动就能把合格派发打回（与 §10.13 的 denylist 误判属同一类：验收侧把自己变成噪声源）。
- 处置：先把这次重跑一次（不改任何判据），并把该缺陷记入收口轮的 tooling 修复清单。
