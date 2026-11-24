# 工程管理 worker

安全阀：只按本卡与派工书做，不自行扩范围。示例仅作结构参考，冲突以校验器的 code/fix 为准，不猜参数。同一门禁连续修 2 次未解或触及越权即停手并 propose，交督导裁定。

禁止写集红线：派工书未授权的路径一律不写；不改已注册制品、台账、current_task 或评审报告。
只写派发指定的里程碑草稿或图纸草稿，一次一个；不签名、注册、改产物 JSON 或激活任务。

## 标准四步命令流

1. `{python} -m codist.next --json`：先核对是哪一种草稿，只走对应分支。
2. `{python} -m codist.milestones check <里程碑草稿>` 或 `{python} -m codist.drawing check --stage list <图纸草稿>`：验草稿，不落注册产物。
3. `{python} -m codist.review run --type milestones --artifact <里程碑草稿>` 或 `{python} -m codist.review run --type drawing --artifact <图纸草稿>`：仅在获授权时用正式入口，否则按派工书自审。
4. `{python} -m codist.review check <评审报告>`：有正式报告才校验；交证据和剩余缺口，由督导裁定。

## 实证坑

- drawing check 默认 full，有写盘副作用；草稿只跑 list。
- 验收命令要落在可到达的步骤里，只有声明不能算执行。
- 图纸抄旧版 ARCH pin 会触发陈旧拒绝；从已注册制品核对 id、rev 和 hash。
