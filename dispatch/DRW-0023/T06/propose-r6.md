# DRW-0023 rev7 / T06：propose(repair)

**请求将 src/codist/plan_model.py 补登到 T06 的 modified。** 第六轮只读评审为 fail（P0=0、P1=3、P2=0）。首条 P1/R15 卡在历史暂缓的归属：plan_model.fold_skips 对缺 drawing_id 的事件使用调用方图纸作为归属，而 L1/L2 使用事件发生前已激活的图纸。同一个旧事件可被两套消费者归给不同图纸。plan_model.py 不在 rev7 写集内，未改动。

## 已复现

1. 用临时账本写入旧版形状：DRW-0001 激活后暂缓裸 T01，事件无 drawing_id、无 resume_after；随后用现版写入裸 T01 的恢复。现版恢复归属 DRW-0001；以 DRW-0001 为入参的 fold 返回空，以 DRW-0002 为入参的 fold 抛出 SkipStateError；drawing_checks 的检查会将此报为 E_DEPEND_SKIPPED。
2. 不能靠不固化新恢复来兼容：在上述两事件之间新增 DRW-0002 自己的 T01 暂缓，再模拟无归属的恢复，DRW-0002 的 fold 会错误清掉它自己的暂缓。

## 请求裁定

允许 fold_skips 在只读时，先用已有的验真账本顺序解析历史裸暂缓/恢复归属；只有缺乏可证上下文的旧输入才保留原兼容回退。不要改写账本，也不另建状态真值。获准后补两图升级夹具，断言历史事件字节不变、另一张图的独立暂缓不受影响。同时在已授权写集内补上另两条 P1：拒绝冲突的 rev/revision；将恢复的图纸/任务归属与验收证据的精确版本分开，避免未知版本导致提示与 skip fold 分歧。修复后重跑验收和只读评审。

现有证据：C-01 原始红为退出 1（ModuleNotFoundError）；本轮 AC-191 c1/c2 均为退出 0，专项 9 条、相关回归 199 条通过；架构检查退出 0，7 条 W_ARCH_PLANNED_MATERIALIZED，未新增其他告警。原始输出见 run/01-c01-red.out 和 run/56–60，最终评审记录见 review-r6.json。当前未通过评审，report.md 仍为空；等待督导补登，不越权施工。
