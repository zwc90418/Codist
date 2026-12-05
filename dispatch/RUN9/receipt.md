# RUN9 最终候选状态（r2 已完成）

当前 E:\codist_run9\drawings\DRW-0001.md 是 rev2 候选；8 任务、64 步、17 交付物、13 AC、26 原 case；8 组 red/green 原样保留。E:\codist_run9\drawings\REGISTRY.json 只有 rev1，E:\codist_run9\drawings\DRW-0001.rev2.json 不存在。不能用 rev1 的注册成功声称修订稿已注册。

## r1 后补充证据

| 次序 | 插件入口之后的命令 | 退出码 | 摘要 |
|---|---|---:|---|
| 7 | drawing check drawings/DRW-0001.md --stage list | 2 | E_DRY_RUN_OPEN×1，另 5 warning |
| 8 | drawing check drawings/DRW-0001.md | 2 | E_DRY_RUN_OPEN×1，另 5 warning；停止，不注册 |

原文：`E_DRY_RUN_OPEN dispatch\DRW-0001\dry-run.md: 干跑记录不是这一稿（既没有本块 revision，也没有 drawing_hash 前 8 位）`。
工具 fix：`把 dry-run.md 里每条缺口标成已处置（有落点或 DEC）`。该 fix 未直接解释版本/hash 绑定的错误消息。现有干跑记录属于继承制品；本轮允许改动列表不含它。未编辑/删除/重签它，未将本轮忠实性复审伪装成独立施工干跑。按派工要求 full 被拒后停止。该码只在本轮撞 2 次，无第三次重试。

累计 8 次 codist CLI / 3 次非零；首轮结构错误历史 95 条 + rev2 干跑绑定错误 2 次各 1 条，不能合并成“最终 97 个错误”。当前 full 仅 1 个 block。旧 summary 的 E_COVERS_DECLARED 是作者提取 bug；已在 E:\codist_run9\run\gates.log 追加更正（不是调用），保留原行 273/297 和原始 warning 输出。之后摘要仅提取行首完整 E_ 码。

r1 命令先按用户原式执行：Get-Content F:\codist\dispatch\RUN9\review-task-r1.md -Raw -Encoding UTF8 | codex exec -m gpt-6.1-sol -c model_reasoning_effort=high -s read-only -C E:\codist_run9 -o F:\codist\dispatch\RUN9\codex-r1.md -；exit 1：`Not inside a trusted directory and --skip-git-repo-check was not specified.`
同命令加 `--skip-git-repo-check` 后 exit 0，保持 read-only，不建 .git，不绕过 codist 门。评审者未运行测试或 codist CLI。原文 F:\codist\dispatch\RUN9\codex-r1.md。

r1：P0=0/P1=0/P2=7/P3=0；作者可修 3 项：最终 plan 消费者接线、JSON/SQL argv 合同、日志 warning 摘要。工具/skill 4 项：raw 工作稿版本推导、四问/N4 教学、八问/步骤运行器教学、records=ok 边界及错误 RUN9 归因。作者三项已在候选和追加注释中处理，待 r2 核验；四项被测对象缺陷不改，不降级。
AC 判级原文为 strong 11、weak 2、unverifiable 0；weak 为 AC-07/08，各有替代命令与静态复核路径。不是全填 strong；判级只指 N4 声明质量，不表示测试通过。未创建正式 codist/review@2 报告、未执行其完整放行门。

rev2 修订：AC-07 的全部原 case/expected/evidence 从 T02 移交 T08，最终消费者交付后收集；AC-02 的完整原 case/expected/evidence 从 T01 移至 T02，使每任务仍有完整 AC。T01 保留 AC-09/106。原测试创建时点不后移，所有 case 命令/退出码保持；没有删 red、步骤或断言。新增 3 个真实 plan subprocess 的多段成功、缺段拒绝、seq 空洞拒绝步骤，W-15 改绑这些最终消费者证据。
EP-03 的真实 invoke 为 `{python} -m codist.plan --stdout [--json] [--sql SQL]`；正文和 test_queries 的 expected 给文本、JSON、SQL JOIN、UPDATE/多语句拒绝及无副作用的具体 argv/输出矩阵。还修复了复查发现的顶层 title 遗留问号，合法升版，不原地改写 rev1。
所有改动只在候选图纸、允许的占位/日志/progress/回执；无实现/测试。r2 是定向只读复核，不是产品终审或独立施工干跑。

## 维护者事项（不降 P2，不在本轮修改）

| r1 finding | 级别 | 归属 owner | 到期条件 |
|---|---|---|---|
| 4 raw 工作稿定位下一版 | P2 | codist review_model 维护者 | 下次工具验收前核目标 revision 与 input 一致 |
| 5 四问/N4 教学缺口 | P2 | codist-review skill 维护者 | 下一轮冷启动前补题面/字段/正反例 |
| 6 八问/步骤解析范围 | P2 | codist-drawing/flow skill 维护者 | 下一轮冷启动前补 q/ref 与 scaffold 示例 |
| 7 records=ok/错误 RUN9 归因 | P2 | codist-review skill 维护者 | 下一轮冷启动前准确描述扫描边界并更正归因 |
| rev2 干跑记录不匹配 | 尚未判 severity 的阻断事实 | 本实验督导 | 另行授权并组织针对 rev2 的真实干跑后才可重跑注册 |

本表是实验回执中的维护者记录，不冒充工具债务账本核销或正式清账。P2 被测缺陷仍开放。

## 变动与不可证明的最新补充

人工改动清单新增 E:\codist_run9\reviews\DRW-0001.rev2.placeholder.json；rev1 placeholder/快照/注册事件均保留。没有新建 dispatch 记录，没有手改 ledger/REGISTRY，rev2 full 失败不产生注册快照。外部新增 review-task-r2.md / codex-r2.md（同唯一授权例外目录）。所有沙箱证据路径均为 E:\codist_run9\...。
以下旧章节是 r1 实际所审的 rev1 历史快照，保留其当时统计与字节 hash，不能当作当前 rev2 状态。

rev2 MD 字节 sha256：5c352090c1727ec2f2e2491ff715dedcdbcc1dc8473150b5ed5cbb2ee7c3fd22；候选内容 hash：d5def9b48687e2c8a7dd332778316ca3ebad402bb9b848eed7962ea575e81b5f。

# RUN9 回执（评审前草稿）

## 已发生的命令与结果

以下 codist 调用均先 Set-Location E:\codist_run9，使用 E:\codist_run9\plugins\codist\bin\codist.cmd；完整原始门禁输出追加在 E:\codist_run9\run\gates.log 的 RUN9 段。wrapper 本身不写 log，因此本轮每次由调用方追加，不冒用历史调用行。

| 次序 | 命令（上述插件入口之后的参数） | 退出码 | 实际结果 |
|---|---|---|---|
| 1 | next | 0 | drawing；写 M1 第一张图纸；缺 drawing.validated |
| 2 | drawing check drawings/DRW-0001.md --stage list | 2 | 95 个 block，5 个 warning |
| 3 | drawing check drawings/DRW-0001.md --stage list | 0 | 3 covers + 2 terminal exemption warning，无 block |
| 4 | drawing check drawings/DRW-0001.md --stage list | 0 | 注册前补强具体负例后同样仅 5 warning |
| 5 | drawing check drawings/DRW-0001.md | 0 | 工具注册 rev1；仅 5 warning；未执行图纸证据命令 |
| 6 | review check --type drawing --root . | 0 | 原文：review check: type=drawing root=. records=ok；只核占位记录 |

首轮 block：E_CHECKLIST_MISSING 64、E_STEP_INTENT 17、E_STEP_CMD_UNRESOLVED 8、E_FORBIDDEN_INVALID 5、E_TRACE_EMPTY 1。未连续三次撞同码，未触发 blocked 规则。全部 warning 不作功能 pass。
首轮 E_STEP_INTENT 的位置（任务/steps.n）：T01/1,8,9；T02/1；T03/1；T04/1,6,7；T05/1,6,7；T06/1；T07/1；T08/1,4,6,8。E_DONE_WHEN_NO_FAIL=0、E_STEP_CONSUMES_BEFORE_PRODUCE=0。

## 改法与忠实性

首次用 PowerShell 向 Python stdin 传中文，默认管道编码将新写文字转为问号；发现后设置 UTF-8 OutputEncoding，并重建全部描述、八问和断言。没有修改任何输入文档、工具或 skill。
八问 question/answer 改成校验器 q/ref；forbidden 目录改为 /** glob；collect-only/语法不能充当产品验收。compileall 不在步骤白名单，保留语法/导入/非零 case 收集的验证目的，改为真实 scaffold unittest（未来交付的 ScaffoldTests.test_importable），不是假命令。
T08 必须认领整条 AC；把 AC-108 和它两个原 case/expected/evidence 从 T05 整条移交 T08，T05 保留 AC-06；总步骤未删，原 26 命令及 expect_exit=0 均保留。本轮加 5 条集成负例步骤后总计 61。
注册前主动核接线：recover 不能把有效链上的 HEAD 恢复当作 E_HEAD_MISMATCH 拒绝；改用真实坏链恢复负例，HEAD 拒绝单列在 verify 边。canonical 哈希负例改为其实际路径合同，render 缺 task_id 绑定 E_FIELD_MISSING；无全局统一缺字段码。
图纸所有实现、red/green、case、CLI/e2e 命令都是待施工合同。本轮从未运行它们，compileall/scaffold 也未执行。red=业务 AssertionError，缺文件/ImportError/0 tests 不算。

## M6 可核与未覆盖范围

review check 未要求 --artifact，也不生成报告；records=ok 不代表四问评审发生。记录是 E:\codist_run9\reviews\DRW-0001.rev1.placeholder.json，终审债 M8。
额外只读调用 review_model.axes（非 CLI invocation；原始 JSON 已追加 gates.log）：
- axes('.', 'drawing', 'drawings/DRW-0001.md') => type=drawing, mode=delta, stage=已出图未开工, revision=2, previous_revisions=[1]。
- axes('.', 'drawing', 'drawings/DRW-0001.rev1.json') => type=drawing, mode=baseline, stage=已出图未开工, revision=1, previous_revisions=[]。
工作稿机器块仍 revision=1；此路径定位语义需维护者判断，worker 未改工具，也没有把 delta 冒写成 baseline。
review_schema.py 的 REPORT_FIELDS/INPUT_FIELDS/COVERAGE_FIELDS 要求 codist/review@2、制品字节 sha256/bytes_len、上游 pin、rubric 与材料哈希、四面 coverage；review_rubric._check_ac_verdicts 要求全部 scope AC，weak/unverifiable 必须 alternative。review skill 给替代命令、文件或 manual why/judge/due 的方向；四问题面/精确报告形状须读源码。完整 @2 报告门、P0–P3 放行门未在本轮执行，不能由源码阅读推定其运行通过。

## 产物与 pin

E:\codist_run9\drawings\DRW-0001.md：schema codist/drawing@7；rev1；8 任务、61 步骤、17 交付物、13 AC、26 原 case。
PRD-0001 rev1 内容 pin 3c7c986fa938cfdf24d1c4851f981ef0fa876458c247a948362b0deba75758c1。
ARCH-0001 rev1 内容 pin 179719de4b87b2703902eae25473a3b8a268e8dba7e572a0ccf73b8edf79c828。
图纸内容 hash 4637129c2e77d4350183209e18a0cdf32211e334143aa41644f686350a1c4dc5。
原始 MD 字节 sha256 cb4ef3f7b732f549728c0fcce0fbad9cdef3fa1e5529037c9cfb9fb83b2885cc；工具快照字节 sha256 720e4958503090a08517fc3bde330834c05023dfd6d337bd13598813f71eebdc。

## 改动清单

人工仅新建/修改：
- E:\codist_run9\drawings\DRW-0001.md
- E:\codist_run9\run\gates.log（只追加本轮命令与原始输出、标明非调用的 axes 诊断）
- E:\codist_run9\docs\progress.md（只追加 RUN9 说明，旧实验记录原样保留）
- E:\codist_run9\reviews\DRW-0001.rev1.placeholder.json（固定模板/当前 hash，未写 pass）
工具 full 自动生成/更新：E:\codist_run9\drawings\DRW-0001.rev1.json、E:\codist_run9\drawings\REGISTRY.json、E:\codist_run9\ledger\ 下的追加事件和缓存。这些不是手改；没有调用不存在的 drawing register。
外部例外目录仅写本派工要求的 worker-report.md、receipt.md、review-task-r1.md 和 codex-r1.md（需要复审时同目录 r2）；不读 F:\codist 的任何输入/答案，不写其余目录。

## 未能证明

任何实现正确性、负例真实返回码、26 case 已执行、red→green 收据、全部接线真实调用覆盖、OS 锁/恢复/轮转行为均未获运行证明。无 src/、tests/。M6 语义门完整 @2 运行未验证；终审/独立性和开工条件未成立。对图纸作者的只读自评审仍待返回。

## r2 完成与最终结论（覆盖上文“待返回”状态）

命令（先 Set-Location E:\codist_run9）：
```powershell
$OutputEncoding=[System.Text.UTF8Encoding]::new($false)
Get-Content F:\codist\dispatch\RUN9\review-task-r2.md -Raw -Encoding UTF8 | codex exec -m gpt-6.1-sol -c 'model_reasoning_effort="high"' -s read-only --skip-git-repo-check -C E:\codist_run9 -o F:\codist\dispatch\RUN9\codex-r2.md -
```
退出码 0；原文 F:\codist\dispatch\RUN9\codex-r2.md。评审未运行测试、图纸证据或 codist CLI，未改文件；确认作者三项 P2 全部关闭，无新增作者问题，不需第三轮。本结论是忠实性/N4 声明复核，不能充当正式 codist/review@2、独立施工干跑或产品终审。

最终作者开放 P0/P1/P2=0/0/0；工具/skill 开放 P0/P1/P2=0/0/4。总体开放 P0/P1/P2=0/0/4，四项仍按上表交维护者处理，不降级、不冒称清账。E_DRY_RUN_OPEN 另列为尚未判 severity 的门禁阻断事实。r2 确认 26 原 case 命令/退出码/预期未变，8 组 red→green 保留；当前候选 8 任务/64 步/17 交付物/13 AC/26 case，日志 8 次 CLI/3 次非零。

最后 codist 门仍是 E:\codist_run9\plugins\codist\bin\codist.cmd drawing check drawings/DRW-0001.md，exit 2、E_DRY_RUN_OPEN×1；r2 后没有改图、重跑门禁、编辑既有干跑或注册。E:\codist_run9\drawings\REGISTRY.json 仍仅 rev1；当前 rev2 未注册，内容与上述 rev2 hash 不变。未能证明列表继续有效，独立性、正式语义放行与开工条件均未成立。

最终人工改动清单（沙箱）：E:\codist_run9\drawings\DRW-0001.md；E:\codist_run9\run\gates.log（追加）；E:\codist_run9\docs\progress.md（追加）；E:\codist_run9\reviews\DRW-0001.rev1.placeholder.json；E:\codist_run9\reviews\DRW-0001.rev2.placeholder.json。注册 rev1 的快照、REGISTRY、ledger 由工具产生，未手改。外部仅 F:\codist\dispatch\RUN9\worker-report.md、receipt.md、review-task-r1.md、codex-r1.md、review-task-r2.md、codex-r2.md。
