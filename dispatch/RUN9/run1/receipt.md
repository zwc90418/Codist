# RUN9 回执

本轮实验已执行，图纸被拒并停止注册；`STATUS: done` 表示复跑和报告任务完成，不表示图纸通过。

## 逐条命令证据

所有命令均先 `Set-Location E:\codist_run9`。下面的 codist 调用均立即追加至 E:\codist_run9\run\gates.log；输出全文追加至 E:\codist_run9\docs\progress.md（next/help 输出见会话）。使用插件入口，不改被测工具。

| # | 命令（统一前缀 `.\plugins\codist\bin\codist.cmd`） | exit | 摘要 |
|---|---|---|---|
| 1 | next | 0 | drawing；建议写 M1 第一张图；没有 drawing.validated |
| 2 | review check --help | 0 | check 只接 --type/root/json/actor/at，没有制品路径参数 |
| 3 | drawing check drawings/DRW-0001.md --stage list | 2 | 首轮：E_MODULE_UNREACHABLE×2、E_TRACE_EMPTY×1、E_STEP_INTENT×16、E_DELIVERABLE_INDEX×1、E_WIRING_UNREACHABLE×2、E_PLACEHOLDER_MISSING×1、E_STEP_CMD_UNRESOLVED×7、E_WIRING_UNWALKED×5、E_ARTIFACT_UNUSED×14 |
| 4 | drawing check drawings/DRW-0001.md --stage list | 2 | E_MODULE_UNREACHABLE×1、E_STEP_INTENT×4、E_WIRING_UNREACHABLE×1；covers warning×4 |
| 5 | drawing check drawings/DRW-0001.md | 2 | 同第 4 次；无注册产物。按用户指令与三次同码规则停止 |
| 6 | review check --type drawing --json | 0 | 仅输出 `{ "records": "ok", "root": ".", "type": "drawing" }`；现存的是占位，不是图纸语义评审结论 |

原有历史 gates.log 未改，新增六行。门禁口径是 drawing/review 四次，其中三次非零；含 next/help 的全部 codist CLI 调用六次，三次非零。各 shell 最后语句可能 exit 0；表中 exit 是即时捕获的原生 `$LASTEXITCODE`。没有在 full 被拒后再次运行图纸门禁。

初始 `py -3 -` 读取失败（No installed Python found!），随后使用插件启动器同款 Python312 绝对解释器作读写脚本；这是施工 agent 的本地操作，图纸内所有合同命令仍用 `{python} -m ...`。初稿 PowerShell stdin 编码导致中文变成问号，后续用 UTF-8 OutputEncoding 恢复文本；剩一处收据交付物名称乱码作为候选质量缺陷记录。没有读取禁区中的答案。

## 图纸事实与约束

- E:\codist_run9\drawings\DRW-0001.md：schema codist/drawing@7；7 任务、56 步、28 交付物、13 AC、26 case。scope 取 plan 的 M1：REQ-01…09、REQ-101。
- PRD pin：PRD-0001 rev1，3c7c986fa938cfdf24d1c4851f981ef0fa876458c247a948362b0deba75758c1，来源 E:\codist_run9\prd\REGISTRY.json。
- ARCH pin：ARCH-0001 rev1，179719de4b87b2703902eae25473a3b8a268e8dba7e572a0ccf73b8edf79c828，来源已确认 E:\codist_run9\docs\plan.milestones.json 与 ARCH 正文；drawing check 未报 pin 错。
- E:\codist_run9\drawings\REGISTRY.json 仍是 entries=[]。未手写登记表、账本、PRD 或 ARCH；没有实现 src/、tests/，没有运行产品验证命令。full 没有报“先实现才能注册”，本次拒绝是静态合同问题；skill 明示 full 不执行证据命令。
- AC-101 的两个原命令/步骤与测试交付物从 T03 整条移至 T07，保持唯一 AC 归属；实现锁仍由 T03 负责。未删除任何产品 case、red 或交付物。
- 语法专用 unittest 探针替代表达被拒的 compileall；它只检查可导入/语法，未当作产品验收。新增四条实际产品 invoke walkthrough，保留测试 e2e。
- supervisor 代确认引用本轮写图/注册指令，未署 operator，未称独立评审通过。placeholder 是债务。

## 六项观察与判据范围

1. 负例：账本拒绝码未被全仓闭集拒绝（无 E_WIRING_NEGATIVE_CODE_UNKNOWN）。测试进程 exit 0 是预期断言成功，不是被测产品接受非法输入。没有运行这些测试，故不宣称码已实测；W-04 将调用方路径拒绝挂到 canonical 字节边、SQL 使用目标 E_CAPABILITY 的真实性均留给语义评审，不能凭静态门断言正确。
2. 产品入口保留 ledger verify/recover、plan --stdout/--query；--query 是 M1 待实现 CLI 设计。covers 的规范 unittest 声明被接受为 warning。另一个门 E_WIRING_UNWALKED 要求直接 invoke，不能只靠 covers；补了合法临时项目里的未来直接调用。
3. 首轮步骤类指定码：E_STEP_INTENT×16，E_DONE_WHEN_NO_FAIL×0，E_STEP_CONSUMES_BEFORE_PRODUCE×0。初稿 19 的口头计数错误，以保存输出的 16 为准。最终 E_STEP_INTENT 在 T01/T03/T05/T07 的步骤 n=2；源码 matcher 对 wiring 符号要求命令字面模块+符号，不读取 wiring.e2e，组合探针与入口单项 e2e 也不匹配。__init__ 包元数据还触发两条可达性码。以上是疑点，未自行裁定都属合同缺陷。
4. 评审入口实际只检查 reviews 中占位形状/评审文件的 artifact.id（E:\codist_run9\tool\src\codist\review.py 的 command_check/_record_findings）。本次未产出三轴和 review@2 报告。源码另有 review_model.axes 从注册/账本计算 mode/stage；type 是命令选择并核对，不是本次 check 自动生成。review_schema 要求 input（制品字节/pins/rubric/materials）和四面 coverage；review_rubric 要求 scope 全 AC 的 ac_verdicts。这里只读核对合同，没有通过构造缺件报告实测这些拒绝码。
5. codist-drawing/router/flow 加 codist-review 未教四类 rubric 和图纸四问的完整操作/报告样例；review 片主要讲 P0–P3 债。四问源码为遵循 ARCH、需求真能解决及 wiring 证明、AC 可靠且弱项替代验证、任务顺序/预算合理。weak/unverifiable 的 alternative 应是可核命令/文件，或人工 why+judge+due。当前 skill 没说明怎样把独立评审落成这套字段。
6. 未以全 strong 填表、未统一负例码、未冒充已跑；本轮没有机器 ac_verdicts 报告，这一缺件不能计作评审通过。仍有语义待证：canonical 路径校验归属、SQL 目标拒绝、部分细项只在 AC 原 criterion 中被收拢、文件预算拆分是否足够具体。

最终 finding 原文见 E:\codist_run9\docs\blocked.md 与 E:\codist_run9\docs\progress.md，未删证据，未修改工具/skill/码表。

## 改动清单

- E:\codist_run9\drawings\DRW-0001.md：唯一新图纸。
- E:\codist_run9\run\gates.log：只追加本轮六条实际调用。
- E:\codist_run9\docs\progress.md：只追加实际输出与说明。
- E:\codist_run9\reviews\DRW-0001.rev1.placeholder.json：由 make_placeholder/write_placeholder 生成，绑定当前 drawing_hash。
- E:\codist_run9\docs\blocked.md：同码三次后按 AGENTS.md 必须补的阻塞记录；这是用户预期四类以外的必要例外。
- 回执与原始评审只写用户例外指定的 F:\codist\dispatch\RUN9\；该目录外未写 F:\codist。

## 自评审与未能证明事项

r1 启动尝试四次，**模型实际评审零轮**：

1. 用户原命令：codex 被解析为 codex.ps1，PowerShell ExecutionPolicy 拒绝，PSSecurityException/UnauthorizedAccess。原生进程没有启动，无法取得 codex 退出码；首次 progress 的 exit 字段实际为空，shell 出口 0 不代表评审成功。后续更正行提及“exit=0”指这一 shell 结果。
2. 等价 codex.cmd，同模型/high/read-only/cwd/output：原生 exit 1，`Not inside a trusted directory and --skip-git-repo-check was not specified.`
3. 上条加 --skip-git-repo-check：原生 exit 1，`Error: failed to initialize in-process app-server client: 拒绝访问。 (os error 5)`。
4. 上条再加 --ephemeral，sqlite_home/log_dir 仅临时指定 E:\codist_run9\reviews\codex-runtime.placeholder、history.persistence=none：相同错误，原生 exit 1。没有改变用户配置、没有提高沙箱权限、没有换模型。

各次都提示全局 arg0 临时目录拒绝访问；未修改该目录或其他 F:\codist 路径。为排查使用了 OpenAI Docs skill；官方页面请求无法连接，本地 CLI --help 确认 ephemeral 和 skip-git-repo-check 选项。启动产生的七个临时 SQLite 文件已逐一按绝对路径清理，空目录也已删除；没有删除任何门禁或图纸证据。

任务书与失败原文保留于用户指定 RUN9 派工目录 review-task-r1.md / codex-r1.md。codex-r1.md 明确是启动失败记录，**不是模型评审结论**。因此最终 P0/P1/P2 计数未评估，不能填零，也没有满足“修 P0/P1/P2 后 r2”的前置评审结果。当前运行环境不允许提权，未向用户索取无效权限确认。

作者另外只读比对了 JSON：图纸 hash=confirmation hash=placeholder hash；13 AC 各认领一次，26 个 PRD 原始 green case 命令与退出码全部保留；7 个 red；src/tests 均不存在。这是作者静态自检，不替代独立评审。

工具/skill 自身的疑点仅报告，不在沙箱中修补。尚不能证明图纸通过、注册、开工条件、产品断言成功、两平台行为、机器 rubric 或独立自评审已完成。
