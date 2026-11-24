# 干跑：DRW-0024 **rev2** 候选（重钉 + 声明回登）独立只读评审

你是**独立只读干跑者**。仓库 `F:\codist`。你不写任何文件、不改 Git、不跑全量测试套件、不注册图纸。
唯一任务：读**将要签的这一版**候选，判断它是否真的"把图上写的对齐实际发生的"，并找出会导致返工的实质缺口。

## 对象（候选，未注册）

- 候选 md：`dispatch/M8/M8B/DRW-0024.rev2.md`（散文 + 尾部 ```codist-drawing 机器块）
- 候选块：`dispatch/M8/M8B/DRW-0024.rev2.block.json`（与 md 内块一致）
- 当前注册版（父版）：`drawings/DRW-0024.md`（rev1）
- 变更说明：候选 md 的 `## 6. rev2 变更说明`
- 占位评审记录：`reviews/DRW-0024.rev2.placeholder.json`

## 允许的命令（除此之外不要执行）

```
py -X utf8 -m codist.drawing check dispatch/M8/M8B/DRW-0024.rev2.md --stage list
git log --oneline -6
git show --name-only --pretty=format: <某个 commit>
git diff --stat HEAD -- <path>
```

## 要逐条核的事（每条给"文件:行/字段"定位）

1. **重钉**：候选的 `architecture.arch` 是否指向 ARCH 当前头（`arch/ARCH-0001.md` 机器块的 revision 与 hash）；
   `prd` 是否仍钉 PRD-0001 rev37 且 hash 与 `prd/PRD-0001.md` 一致。
2. **声明回登是否与提交对得上**：候选给 T01–T05 新增的 28 条 `modified`/`created`，
   逐条用 `git show --name-only` 核对该任务提交里**真的有这个文件**；有没有"登记了但提交里没有"（假登记）
   或"提交里有但没登记"（漏登记）。T01=`e9e0d1f`、T02=`c8e5558`、T03=`ec9a6b7`、T04=`34af6eb`、T05=`18623d5`。
3. **删掉的那条声明**：rev1 把 `src/codist/review_schema.py` 登记为 `modified`；候选删掉了。
   用 `git diff HEAD -- src/codist/review_schema.py` 核实它确实逐字节未改（注意：`git show | py` 会把 LF 换 CRLF，
   要比字节请直接读文件）。
4. **消费边改挂**：`T02/D-01`、`D-02` 的 `consumes` 已删除，`EP-02` 新增 `consumes: review_report#ReviewReport`
   还是 `code_bundle#CodeBundle`？**核对它挂的符号是否与"T02 的测试入口真的消费的东西"一致**，
   以及"生产者任务早于消费者任务"是否成立（`E_ARTIFACT_UNUSED` / `E_STEP_CONSUMES_BEFORE_PRODUCE` 是否真的消失）。
5. **纪律契约**：`T02/D-01` 的 `shape` 是否写清 `codist/discipline@1`（`arch/discipline.json`）是唯一权威；
   仓里 `src/codist/**` 是否还有第二份纪律清单副本（`grep` 即可）。
6. **范围未动**：`scope.req_refs` / `scope.ac_refs`、10 条 AC 的 `steps[].run.cmd`、`entrypoints[].invoke/e2e`、
   `wiring[]` 与 rev1 **逐字相同**（允许的差异只有 `EP-02.consumes`、`T02` 两条 deliverable 的 `consumes` 删除、
   T02/D-01 的 shape 追加、以及 T01–T05 的 `declarations`）。
7. **可施工性**：改完这些之后，`drawing check --stage list` 是否仍有 error 级 finding（warn 不算）。

## 输出格式（直接写进最终消息；我会落盘到 `dispatch/DRW-0024/dry-run.rev2.md`）

第一行必须是（把 64 位 hash 算出来写全，不许写省略号）：

```
drawing_hash: <候选块的 drawing_hash 全 64 位>
```

然后：

```
# 干跑结论：<通过 / 有缺口>
## P1（必须改）
1. [文件:字段/行] 问题 → 建议
## P2（建议改）
1. ...
## 我确认没问题的点（简短）
```

只写你**真的读过并核对过**的结论；不确定就写"未核"。不要凑条数，也不要放过"声明与提交对不上"这类硬伤。
