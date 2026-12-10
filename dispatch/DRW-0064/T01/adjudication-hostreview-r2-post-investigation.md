# DRW-0064/T01 codex astra 独立调查裁决：确认六项，暂不启第三轮

## 结论

`codex / gpt-6.2-astra / xhigh / 只读` 调查已正常结束（exit 0）。报告 `dispatch/M10/investigation-t01-hostreview-r2.md` 确认正式 HostReview 的六条 finding 全部成立，维持 **P0=0、P1=3、P2=3、P3=0**，T01 继续 **NO-GO**。

调查建议方案 A：三个 P1 收敛到“同一连续可见前缀”的入口契约，修复 F-04 已证实的两条同构写入口，按 R16 迁出 adhoc 工作区审计职责，并单独处理 C-01 历史红证缺件。

在操作员明确授权前，督导**不启动第三轮施工**：前两轮授权均有明确边界，seq 2136 只授权调查；方案 A 还涉及新生产模块、ARCH 模块映射与图纸 amend。C-01 若最终不可恢复，任何证据豁免或验收义务变更均属操作员权限。

## 调查与证据身份

- 作业：`pwsh-bf753173a54f4cc4`，2026-12-09T21:50:01+08:00 结束，exit 0。
- 提示词：`dispatch/M10/investigation-t01-hostreview-r2-prompt.md`，SHA-256 `de2ddbb82c7f3ee5258c643f5668d68242ef21820e53bdfbfe1d14714e87ebbc9`。
- 原始产出：`run/t01-astra-investigation-r2-20261209/stdout.log`，30,731 B；stderr 968,385 B。
- 发布版报告：`dispatch/M10/investigation-t01-hostreview-r2.md`；仅将机器绝对链接改为仓库相对链接，结论未改。SHA-256 `7cd1d3e0573a3098d9683e65b0f74382118cdefc77450ad7c4fefbc5892a6c21`。
- 调查只读，未改生产/测试/账本/图纸/正式报告/配置或 Git，未跑测试套件，未启动子代理。

## 关键裁定

1. **F-01/F-02/F-03 为真 P1**。共同机制是已持锁或已调用时间地基的入口，后续判据仍取得另一份事件集合；F-02 另有跨锁选图、恢复键与回调时点问题。
2. **F-04 为真 P2，且范围扩大**：`review waive` 两个写分支外，`review request` 与有 due 项的 `review tick` 也经共用 `_append_event` 吞掉显式空 `--at`。
3. **F-05 为真 P2，限于当前证据包**：调查核查 3,195 个可读候选输出零命中，另有 160 个目录/文件访问失败；原机或可信备份仍可能存有原件。当前首条门禁记录明确为退出 0，不得改名、改退出码、重造 stdout 或倒填时序。
4. **F-06 为真 P2（R16）**：工作区审计、保护制品指纹与行级写权解析集中在 adhoc 消费，现由 `activation.py` 承担并私有依赖 `supervisor_loop._is_link`；未发现该边构成现行静态环。
5. **门禁根因**：25×4 矩阵按手列路径计数，漏公开 `begin_code_review` 与 `resume_once`；隐藏事实测试未绑定“事实改变哪个入口决定”；AST 门只登记时间调用表达式，不能发现全链传入或 `at or None`；C-01–C-08 不能复原跨机丢失红证。

## 推荐方案与授权边界

推荐操作员选择 **A：授权一次有界结构修复**，范围以调查 §5–§6 为预算：

- `closure.py`、`submit.py`、`supervisor_wake.py`、`supervisor_adhoc.py`、`activation.py`、`supervisor_lease.py`、`supervisor_loop.py`、`review.py`、`tests/test_ledger_time_view.py` 优先在 T01 已声明写集内修复。
- 新增 `supervisor_adhoc_workspace.py` 与对应测试需先完成既有层模块映射、图纸 amend 与 pin 对齐；不得借此做 ARCH 根本变更、缩范围或豁免 P2。
- 保留原 25×4 全部 100 格及既有断言，新增入口登记、隐藏事实因果链、同截止点幂等、显式空参数和证据诚信测试。
- C-01 先追索原机/可信备份；若确失，旧 C-01 继续标缺，任何正式证据处置另行请操作员决定，不在本轮伪造或偷偷豁免。
- 一次施工后只做一次零改动官方 HostReview；若仍有 P0/P1、旧项复发或新同类旁路，立即止损，不再连续追加修复轮次。

## 当前状态

- T01 未受理；PR #6 未更新、不合并；T02 未授权。
- 当前生产/测试字节保持第二轮修复后的冻结状态；本轮只新增调查、裁决与状态记录。
- `codist.next` 仍为 dispatch 阶段、建议派工 T01，但在第三轮授权落定前不启动官方督导，避免自动派发盲补。
