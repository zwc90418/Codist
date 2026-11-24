# M9A-DRAW-FIX：把 `drawings/DRW-0025.md` 与 PRD rev40 的 AC case 对齐（不注册、不 Git）

你是本仓施工 worker。**只改一张图纸的机器块**，目标是让 `codist.drawing check --stage list` 干净。
不注册（不跑 `--stage full`）、不写干跑记录、不建占位、不跑全量套件、不 `codex exec`、不 Git。

## 现场事实（都可自己复核）

- PRD 已是 **rev40**（`prd_hash=54fae0aff72f32e36cdd1bfa88491ec106980b3c5c6408368ec4cfddf70284cd`），
  AC-198…AC-207 是 `verify.kind=cases`，共 **46** 个 case（AC-198:6、AC-199:5、AC-200:4、AC-201:5、
  AC-202:4、AC-203:4、AC-204:5、AC-205:5、AC-206:4、AC-207:4）。
- 本图 `DRW-0025`（M9a）只覆盖 **AC-198 / AC-199 / AC-200 / AC-202**；AC-201/203/204/205/206/207 属 M9b，**不要**认领。
- 图纸草稿是照 PRD rev39 写的，rev40 重写了这些 AC 的 `criterion` 与 `cases`（case 数 30→46、命令也变了），
  所以现在有三类 block：

```
E_AC_CASE_UNPROVEN x 11   认领的 AC 有 case 没有任何一步 expect 点名
E_AC_NOT_EXECUTED  x 17   认领的 case 的验收命令没有任何一步 run 执行
E_DRY_RUN_MISSING  x 1    干跑记录（督导随后写，你别碰）
E_PLACEHOLDER_MISSING x 1 占位/评审记录（督导随后写，你别碰）
```

判据原文在 `src/codist/drawing_checks.py`：
- `E_AC_CASE_UNPROVEN` / `E_STEP_CASE_UNKNOWN`：函数在 ~1710–1765 行（每个 case 必须被**本任务某步的 `expect`**
  以 `AC-198/c4` 形态点名；反向不许点名未认领或不存在 case）；
- `E_AC_NOT_EXECUTED`：另找同文件里的实现，核心是「认领的 case，其 `expected.run` 命令必须被**某一步的 `run.cmd`** 执行」。

## 你要做的

1. **先读 AC 原文**：`prd/PRD-0001.md` 机器块里 AC-198/199/200/202 的 `criterion` 与 `verify.cases`
   （每条 case 有 `id`、`expected.run`，可能还有 `given/when/then` 与负例口径）。
2. **重排 AC 认领**：让每个 AC 只由**一个** task 认领（现在 T02/T03 双认 AC-198、T01/T06 双认 AC-202）。
   按 AC 文本判断谁是主责（例：AC-198 若讲守护锁/tick/心跳/轮转，主责是 `supervisor_loop` 的 T02；
   AC-202 若讲软预算与熔断，主责是 T06）。**在报告里写清每条 AC 归谁、为什么**。
3. **补齐证据链**：主责任务的 `steps[]` 要覆盖该 AC 的每个 case：
   - 该 case 的 `expected.run` 命令出现在某一步的 `run.cmd`（**命令逐字对齐 PRD**，路径/类名/方法名一致）；
   - 同一步（或另一明确步）的 `expect` 点名 `AC-xxx/cN`；
   - 红探针在前、绿在后，保持既有风格；`run.expect_exit` 按 PRD 的期望退出码。
4. **不许改的东西**：`schema/drawing_id/revision/title/milestone/prd/architecture/scope.req_refs/entry/forbidden`、
   task 的 `task_id/title/kind/depends_on`、其他 AC 的既有步骤的语义。只动 `traces.ac_refs`、
   `steps[].run`、`steps[].expect`，以及为达成一致性必须新增的步骤。JSON 保持 2 空格缩进、键顺序与原文一致。
5. **行尾**：文件必须是纯 LF（本仓 `.gitattributes` 是 `* text=auto eol=lf`）。写盘后自查 `crlf` 计数为 0。

## 验收（你自己跑，贴真实输出）

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m codist.drawing check --stage list drawings/DRW-0025.md
```

期望：输出里**只剩** `E_DRY_RUN_MISSING` 与 `E_PLACEHOLDER_MISSING` 两条（这两条属督导侧，
分别由干跑记录与占位补），其余 0 条；退出码非 0 是正常的(因为有这两条)。

## 若判断"这张图按现有任务切分根本证不出这些 AC"

不要硬凑：在报告里写 **`PROPOSE: repair`**，列出哪条 AC 与哪个任务的边界冲突、建议怎么切（例如把
AC-198 的对账 case 从 T02 拆到 T03），并**不要**为了过门禁写假步骤。督导会再派一轮。

## 产物

1. 改好的 `drawings/DRW-0025.md`（**唯一**允许写的业务文件）。
2. `dispatch/M9/DRAW-M9A-FIX/report.md`，含：改了什么（按任务列 before→after）、AC 归属表、
   `--stage list` 的真实输出、行尾自查结果、以及（若有）`PROPOSE:`。

报告只能在 `--stage list` 的真实输出落盘后写；不要预填结论。
