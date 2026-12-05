# toolfix-b9 · 独立调查（第二次：要**完整报告**，不要摘要）

**只读调查**。不要改生产代码/测试/账本/Git。**唯一的写动作**是写这个文件：
`dispatch/M10/toolfix-b9/investigation-r4.md`，而且要**把完整内容直接写进文件**。

上一轮（`investigation-r3.md`）只写了 10 行摘要，把细节“指向报告”却没写出来，等于没有交付。
本轮硬要求：文件里必须真实包含下面 6 个小节，每节都有 `file:line` 证据与明确结论；
**不要压缩成结论句，不要写“详见别处”**。写完再回一句“已写入”即可。

环境：`$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'; $env:PYTHONPATH='F:\codist\src'`；
`{python}` = `E:\python\python.exe -X utf8`，可跑单个用例。

## 已确认的事实（不必重查）

- `tests.test_run_debt` 的 2 failures / 1 error 我已在 HEAD 基线与当前代码各跑一遍：**完全一致**，属既有红（B18），不要计入本轮。
- 工作区 = b9 的 r1+r2 未提交改动（17 文件）。T03 已受理、已提交。
- 外审两轮结论：`dispatch/M10/toolfix-b9/carbon-r1.md`、`carbon-r2.md`。
- 上一轮调查的结论句（本轮请**验证并展开**，不要照抄）：
  「根因是注册事件可以脱离对本次候选的收据核验而追加；即使时钟统一，ARCH 传空路径仍能跳过门；
  建议让四类新注册事件只能由同一个持锁事务追加，把候选字节、授权、收据和事件时点绑定在一起。」

## 必须写进文件的 6 节

### §1 入口普查表（最重要）

列出**所有**能导致 `arch.registered` / `drawing.validated` / `prd.registered` / `milestones.confirmed` 被追加的路径，
一行一个入口，列：入口（CLI 子命令 / 督导代签函数 / 内部 `_commit*` / `--apply` / restore/rollback / 夹具开关 /
只读分支被复用）→ 取时点位置 → 判门位置 → append 位置 → **当前存在哪些旁路**（逐条用 `file:line` 证明）。
必须覆盖外审两轮点到的全部旁路，以及你新发现的（例如 `milestones confirm` 的 `--now` 与墙钟分离、
图纸通用裁决把“缺收据”降级为 `adjudicated` 的那条）。

### §2 根因

用一句话说清，然后用代码证明：为什么“统一了时钟”仍然绕得过去。

### §3 最小根治形态

给出**几何上绕不过**的 API 形态（可以是 `RegistrationTransaction` / 能力凭据 / append 前置钩子），满足：
① 调用方无法自选时点；② 无法跳过收据门；③ 生效前兼容路径必须留可复核标记；④ 不改 REQ/AC/图纸。
写出模块级落点与**预计行数变化**（当前/上限：`drawing.py` 1651/1676、`arch_register.py` 483/489、`prd.py` 804/816、
`supervisor.py` 400/400、`supervisor_queue.py` 388/400、`review_record_gate.py` 395/400、`review_inputs.py` 382/400）。

### §4 撤与留（r2 五条的逐条结论）

r2 引入/保留了这些，逐条给“撤回 / 保留并深化 / 改成什么”，并说明理由：
① `_commit_registration` 的 `path` 参数与 `if path is not None` 分支；② `amend --apply` 把锁内时点传下去但用旧版正本核收据；
③ 代签在锁前签字、锁内只核 `capability_ref` 非空；④ `drawing.py:189` 的 `today or verdict_day(now, None)`（放宽了日期一致性）；
⑤ 代签写临时签稿用默认文本模式（Windows `\r\n` → `\r\r\n`）。

### §5 反例矩阵 + 变异做法

每条旁路一行：旁路 → 怎么造夹具（临时根/临时账本/纯内存）→ 期望拒绝的码与 path → “临时放宽则变红”的变异点（改哪一行生产代码）。
另外列出**绝不能被误杀的正例**（用例名 + 理由），至少包括：生效前合法夹具注册、`amend --apply` 生效后持有效收据成功、
代签生效后有效收据成功、`test_document_registration_cutover` 的 16 例里哪些是正例。

### §6 影响面与风险

只读重放（历史 `--now`）、幂等（重放沿用原事件 `at`）、`--no-placeholder` 夹具、Windows 换行、
`verdict_day` 的历史债务判定（`RUN-DEBT`）——各自怎么保证不被破坏、怎么测。

## 结尾

最后一行给：`RECOMMEND: <在 r2 上继续修 | 先回退 r2 的哪几处再修>` + 一句话理由。
