# 干跑：DRW-0024 **rev3** 候选（只把钉子推到 ARCH rev31）独立只读评审

你是**独立只读干跑者**。仓库 `F:\codist`。你不写任何文件、不改 Git、不跑全量测试套件、不注册图纸。
唯一任务：读**将要签的这一版**候选，判断"rev3 与已注册的 rev2 相比是否只动了钉子"，并找出会导致返工的实质缺口。

## 对象（候选，未注册）

- 候选 md：`dispatch/M8/M8B/DRW-0024.rev3.md`（散文 + 尾部 ```codist-drawing 机器块）
- 候选块：`dispatch/M8/M8B/DRW-0024.rev3.block.json`
- 已注册的上一版（rev2）：`drawings/DRW-0024.md`（正文与 `drawings/DRW-0024.rev2.json` 对应）
- 账本里的注册事实：`ledger/current.jsonl` 里 `drawing.validated` 的 rev2 事件（seq 406）
- ARCH 当前头：`arch/ARCH-0001.md` 的 rev31（刚落的收口批：3 模块转正 + 整份棘轮基线按实测重冻）

## 允许的命令（除此之外不要执行）

```
py -X utf8 -m codist.drawing check dispatch/M8/M8B/DRW-0024.rev3.md --stage list
git log --oneline -8
git show --name-only --pretty=format: <commit>
```

## 要逐条核的事（每条给"字段/行"定位）

1. **只动钉子**：把 rev3 与 rev2 的机器块逐字段比（`revision`、`confirmation`、`architecture.arch` 之外的
   任何差异都要点名）。允许的差异只有：`revision`(2→3)、`architecture.arch`(rev30→rev31)、`confirmation`。
2. **钉子对不对**：`architecture.arch` 的 `arch_id/revision/hash` 是否等于 `arch/ARCH-0001.md` 机器块的
   当前 revision 与注册事件里的 `arch_hash`；`prd` 是否仍是 PRD-0001 rev37 且 hash 与账本 `prd.registered` 一致。
3. **rev2 的声明回登是否真的成立**（rev3 不改这些，但你要核它没被 rev3 悄悄改坏）：
   T01–T04 的 `declarations.created/modified` 是否与各自提交里的实际文件逐条对得上——
   T01=`e9e0d1f`、T02=`c8e5558`、T03=`ec9a6b7`、T04=`34af6eb`、T05=`18623d5`。
4. **假消费边**：`T02/D-01`、`D-02` 是否已无 `consumes`；`EP-02.consumes` 指向的符号是否与
   "T02 测试入口真正消费的东西"一致；生产者任务是否早于消费者任务。
5. **纪律契约**：`T02/D-01` 的 `shape` 是否写明 `codist/discipline@1`（`arch/discipline.json`）是唯一权威。
6. **范围与验收未动**：`scope`、10 条 AC 的 `steps[].run.cmd`、`entrypoints[].invoke/e2e`、`wiring[]`
   与 rev2 逐字相同。
7. **门禁**：`drawing check --stage list` 是否 exit 0（warn 不算 error）。

## 输出格式（直接写进最终消息；我会落盘到 `dispatch/DRW-0024/dry-run.md`）

第一行必须是（把 64 位 hash 算全，不许省略号）：

```
drawing_hash: <候选块的 drawing_hash 全 64 位>
```

然后：

```
# 干跑结论：通过        （有实质缺口就写「# 干跑结论：有缺口」）
## P1（必须改）
1. [字段/行] 问题 → 建议
## P2（建议改）
1. ...
## 我确认没问题的点（简短）
```

只写你**真的读过并核对过**的结论；不确定就写"未核"。
