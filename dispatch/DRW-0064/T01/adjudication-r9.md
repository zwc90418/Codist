# DRW-0064/T01 rev3 r9：astra @2 剩余 P1 修复

## 结论

正式 astra delta @2 已通过官方 `review check`。报告 `reviews/D-214306301b024832bbbf64de2ecb6d7d-r2.json`，SHA-256 `0cf1728391670a2211760ab97a1f765f38d551f40a97ae9f43c1c0fca8b0eb61`，结论 **fail**。F-01/F-02/F-03/F-06/F-07/F-08/F-09/F-10 已 resolved；仍有 4 项 P1 open：

- F-04：pending 拒绝裁决恢复。
- F-05：多事件裁决部分落账恢复。
- F-11：正式 bundle 遗漏 `supervisor_resume.py`。
- F-12：首条拒绝事件落账前中断且时钟回拨时，恢复会提交早于原计划的 journal，随后重放必失败。

F-11 是督导 bundle 重建遗漏，已在重建脚本补入该文件；F-04/F-05 的实现已存在于工作树，待 bundle 绑定与 F-12 修复后由 @3 核销。批准一次有界修复续派，只修 F-12 并补回归，不改已 resolved 项。本裁决不是受理。

## F-12 必须满足

1. pending journal 的原计划时间晚于恢复有效时间时，不得写入 `append_times`、不得追加事件、不得改 journal/账本；保持 pending 原字节并可安全重试。
2. 当恢复有效时间达到或超过原计划时间后，按原计划补写并正常提交；同键重放返回同一事件且零追加。
3. 多事件部分落账场景继续保留已有事件时刻，只为缺失事件生成不早于原计划的 append_times。
4. 新增真实回归：链尾 10:02、原拒绝计划 10:04、恢复读数 10:03 时零写入；10:04 重试成功并幂等重放。
5. 不得用显式 at 绕过生效后写者规则，不得删除 F-04/F-05 既有测试或放宽 journal 校验。

## 执行要求

- 只改 F-12 所需生产代码与测试；优先在有余量的 `supervisor_resume.py` 增加纯域校验，避免 400 行封顶文件膨胀。
- 复跑 C-01–C-08、F-04/F-05/F-12 定向测试与相关 journal 兼容测试，保存真实输出。
- 写 `dispatch/DRW-0064/T01/repair-r9.md`，列修法、file:line、测试与退出码。
- 不请求宿主评审；督导将重建含 `supervisor_resume.py` 的 bundle，并运行归一化 delta astra @3。
- 不写 Git、不手改账本/注册表/图纸机器块/正式评审报告；行数与禁止弱化规则继续有效。

## 证据

- @2 报告 `reviews/D-214306301b024832bbbf64de2ecb6d7d-r2.json` 已通过 `codist.review check`。
- 新 bundle `ee546819…9dee1` 当前 23 路径；下一次重建加入 `supervisor_resume.py`，目标 24 路径、`undeclared=[]`。
- F-12 静态链：`supervisor.py:248,257` 与 `supervisor_resume.py:47-59,110-113`。

## 后续

@3 仍须真实 astra 与督导复跑；P0/P1 未清零不得受理或开 T02。T01 accepted 后先恢复原生 worker 配置并完成逐任务 GitHub 同步。
