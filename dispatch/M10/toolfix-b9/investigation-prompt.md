# toolfix-b9 · 独立调查（为什么两轮都收不敛，以及该怎么根治）

**只读调查**。不要改任何生产代码/测试/账本/Git；只允许写这一个文件：`dispatch/M10/toolfix-b9/investigation-r3.md`。
你可以读任意文件、用纯内存输入调用函数、跑单个用例（`E:\python\python.exe -X utf8 -m unittest <module>`，
环境 `$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'; $env:PYTHONPATH='F:\codist\src'`）。

## 背景

目标（REQ-161 / AC-187 / M10B 的「生效点后不接受占位」）：**文档评审生效之后，任何注册路径都不能在没有有效收据的情况下入账**；
生效之前允许兼容路径，但必须留可复核标记。生效点由账本里的 `doc_review_effective@1`（`operator.override`）决定。

T03 已落地统一策略解析器（`review_inputs.resolve_document_policy`，不变量：
「生效与否只看对象时点；绑定来源只看生效与否；时点不可判定即 stale」）。`toolfix-b9` 负责把它接进**所有注册写入口**。

两轮都失败（都在同一片区域，工作区当前 = r1+r2 未提交）：

| 轮 | 外审结论 | 修后还剩下的 |
|---|---|---|
| r1 | `carbon-r1.md`：P0=1/P1=2/P2=1 | `_commit_registration` 用「是否传了 `at`」决定核不核收据 |
| r2 | `carbon-r2.md`：P0=1/P1=3/P2=1 | ① `path=None` 走 `load_text` 只读分支跳过收据门；② `amend --apply` 用**旧版正本**核新版收据（误拒合法候选）；③ 督导图纸代签用**锁前**授权；④ `today or verdict_day(now, None)` **放宽了**冲突日期检查（新的 fail-open）；⑤ Windows 代签把 `\r\n` 写成 `\r\r\n`（新引入的字节破坏） |

我自己复跑过：`test_document_registration_cutover` 等 104 OK、`test_doc_review_run` 等 244 OK、`arch check` 0、
`drawing check --stage full` pass。所以**失败不是测试红**，是判据在语义上仍有洞，而且修一处冒一处。

## 要你回答（不要写代码补丁，要设计与根因）

1. **根因**：为什么两轮都收不敛？是「时点」这个变量在多条路径上被重复取用（缺一个持有者），
   还是判据被分散在多处（缺一个必经之门），还是别的？给出你从代码里读到的证据（`file:line`）。
2. **入口普查**：把**所有**能导致 `arch.registered` / `drawing.validated` / `prd.registered` / `milestones.confirmed`
   被追加的入口列全（CLI、督导代签、`_commit*`、`--apply`、restore/rollback、夹具开关、只读分支被复用等），
   每个入口标注：谁取时点、谁判门、谁 append、当前有哪些旁路（逐条用代码行证明，含本轮外审那 5 条）。
3. **最小根治形态**：给出一个几何上不可能绕过的 API 形态（例如：把「取时点 + 判门 + append」收进一个
   `RegistrationTransaction`，append 只接受它产出的凭据；或在 append 前统一挂钩子），
   要求：① 调用方**无法**自选时点；② **无法**跳过门；③ 生效前兼容路径必须留痕；④ 不改 REQ/AC/图纸。
   给出模块级落点与预计行数变化（各文件当前行数与上限：`drawing.py` 1651/1676、`arch_register.py` 483/489、
   `prd.py` 804/816、`supervisor.py` 400/400、`supervisor_queue.py` 388/400、`review_record_gate.py` 395/400）。
4. **撤与留**：r2 的五条里，哪几条应当**撤回**（尤其 ④ `verdict_day` 的放宽、⑤ CRLF 破坏——它们是否属于“为了过门而放宽判据”），
   哪几条应当保留并深化？给逐条结论与理由。
5. **反例矩阵**：每一条旁路给一条可执行的反例（怎么造夹具、怎么断言拒绝、期望错误码/路径），
   以及一条“临时放宽则变红”的变异做法；并指出哪些既有正例绝不能被误杀（列出用例名）。
6. **风险与代价**：这个改法会不会影响只读重放、幂等、`--no-placeholder` 夹具、Windows 换行、
   `verdict_day` 的历史债务判定？各自怎么测。

## 输出（`dispatch/M10/toolfix-b9/investigation-r3.md`）

- 首行结论：`VERDICT: root-cause=<一句话> / 是否建议在当前基础上继续修 or 先回退 r2 再改`。
- 六问逐条作答，带 `file:line`。
- 一节「最小实现清单」：按文件列出要改什么（不改代码，只写清单）。
- 一节「反例矩阵表」：旁路 → 反例 → 期望码/路径 → 变异做法。
- 一节「不能误杀的正例」：用例名 + 理由。
