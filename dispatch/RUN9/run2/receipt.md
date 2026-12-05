# RUN9 回执（当前候选待只读自评审）

所有命令先 Set-Location E:\codist_run9；工具使用 E:\codist_run9\plugins\codist\bin\codist.cmd。

| 实际命令 | 退出码 | 摘要 |
|---|---:|---|
| next | 0 | drawing，M1第一图，无drawing.validated |
| drawing check drawings/DRW-0001.md --stage list | 2 | 占位缺失1，入口未走8；步骤三类关注码均0 |
| drawing check drawings/DRW-0001.md | 2 | 补占位/设计督导签名后，入口未走8；不注册，停止图纸门禁 |
| review check --type drawing | 0 | records=ok，仅记录形状，不能作语义pass |

原始输出逐条追加保存在 E:\codist_run9\run\gates.log（本轮4条调用标头，2次非零）。
Python只读调用 codist.review_model.axes('.', 'drawing','drawings/DRW-0001.md') 得到 type=drawing、mode=baseline、stage=里程碑已确认，registered_revisions=[]。
当前图纸文件sha256：903a65318c228c7f939d77a868a9f7dbc65f94aa77b1ce32fe7a2698415b0b2d。

## 原始finding（full的8条同型，EP-01至08）

E_WIRING_UNWALKED /architecture/wiring/0/from: wiring W-01 从入口 entrypoint:EP-01 出发，但创建者 T07 及其下游没有任何步骤执行该入口的 invoke
fix: 在创建者或其下游任务的步骤里跑该入口的 invoke，或删掉这条没人走的 wiring

W_E2E_COVERS_DECLARED /architecture/entrypoints/0/e2e/covers: 入口 EP-01 的 e2e 是测试命令 {python} -m unittest tests.test_contract_portable_hashes，与 invoke {python} -m codist.ledger hash --stdin 不同签名；按 e2e.covers='codist.ledger' 声明它证明的是 codist.ledger （warning，不 block）——确认这条测试真的覆盖该模块，能同签名时优先同签名

没有把invoke改成离线测试套件，也未补没有stdin/隔离root的假绿命令。covers合同与UNWALKED判定是否应同时适用留督导判，不声称已确定工具缺陷。

## 变更清单

- E:\codist_run9\drawings\DRW-0001.md：唯一新设计候选，@7；7任务、75步骤、24交付物、13 AC/26 case、8入口/27接线。
- E:\codist_run9\run\gates.log：只追加本轮命令与实际输出，不改旧记录。
- E:\codist_run9\docs\progress.md：只追加本轮进度和判据。
- E:\codist_run9\reviews\DRW-0001.rev1.placeholder.json：工具helper生成的未评审债，不是pass报告。
- 按派工例外另写 F:\codist\dispatch\RUN9\worker-report.md、receipt.md、review-task-r1.md、codex-r1.md（及必要r2原文）。

没有实现源码/测试文件；没有修改工具、skill、PRD、ARCH、注册表、计划或账本。
设计签名by=supervisor，capability_ref仅引用用户对本图编制/通过后注册的授权，没有冒充operator或独立评审。

## 未证明与教学观察

未证明任何计划测试真实存在/运行、产品码真实返回、覆盖面实际可靠、任务已受理或开工条件成立。
评审check无artifact/report参数，只扫记录；不会自动生成三轴报告或执行四问。三轴用只读API单独核算。
@2输入字段/四问题号/逐AC verdict/替代验证精确形状需读review_schema.py与review_rubric.py；drawing/flow未指向完整报告示例。
本轮指定docs/TODO.md不存在；未另找旧答案。skill中存在提及RUN9的既有说明，只作被测输入，不当作本轮证据。
未运行review run：skill说明需reviewer通道，不能把check当run替代；后续只读codex自评审是派工指定独立会话。
四类rubric与P0–P3在源合同可见，但本轮check未触发它们，不能据此声称新增门已接住语义缺口。


## r1与修订（未重跑图纸门禁）

指定原始codex命令exit1：Not inside a trusted directory and --skip-git-repo-check was not specified.
保持-s read-only，加--skip-git-repo-check重试exit0；原文F:\codist\dispatch\RUN9\codex-r1.md。
r1：P0=0/P1=5/P2=4/P3=0；候选自身P1×4/P2×2，实验阻断P1×1，skill/工具P2×2。
图纸自身修订：恢复400/60/15；先T06读流再T05恢复；局部probe不提前依赖CLI，WiringTests留到T07；能力生产证据移到首个green；逐边具体负例与异常映射，OS锁忙E_LEDGER_BUSY，可修HEAD成功，坏链拒绝；补显式consumes与预算依据；补SQL禁写W-28/IO查询适配；全部原步骤/交付物/case/接线保留。
当前7任务/76步骤/33交付物/13 AC/26 case/8入口/28接线。候选文件sha256：b5816a67ed0d340fb5c190693361296ed2522f7807ec7296aa0ff8d29427b6ff。
full门禁只检查了修前115267字节、sha256=903a65318c228c7f939d77a868a9f7dbc65f94aa77b1ce32fe7a2698415b0b2d的候选；当前修订未重跑list/full。注册表仍空。不得把原门禁结果当作修订通过。
门禁调用仍4/非零2；原两次drawing各有covers×8、unused豁免×24、仅声明顺序×11 warning。
r1全部13 AC判weak且逐条给替代；没有@2机器报告，原因是评审只读会话py启动器报No installed Python found。主会话py可用，两环境不同；不冒充独立机器算轴。
新增probe路径按模块/符号命名，包含对静态边匹配口径的适配信号；要求复用真实原case断言，不允许空探针、跳过或伪造红灯。未声称语义缺口已自然消失，交r2复核。


## 最终只读评审与M6记录验证

r2命令：Set-Location E:\codist_run9；Get-Content F:\codist\dispatch\RUN9\review-task-r2.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6.1-sol -c model_reasoning_effort="high" -s read-only -C E:\codist_run9 -o F:\codist\dispatch\RUN9\codex-r2.md -
实际进程退出0；语义conclusion=fail，进程成功不等于图纸通过。r1重试与r2均使用gpt-6.1-sol/high/read-only，未跑测试/AST/门禁，无改账本行为。
r2总计P0=0/P1=2/P2=5/P3=0；候选自身P1×1/P2×3，外部B1 P1×1、S1/T1 P2×2。
已关闭（声明层）：F1规模、F2前置顺序、F3恢复分类、F6消费关系；未关闭：F4a（W-23绕过恢复from）、F4b（W-19/W-26前置拒绝）、F5（未计接线方法/夹具编写成本）、N1（精确oracle与恢复崩溃窗口）。r2原文含最小修法，全部保留，不降级、不伪造pass。
在本轮“full拒绝即停止”的边界下，保留这份明确失败的候选及残留项；没有再撞图纸门禁、没有继续注册或实施。不能声称P0/P1/P2已清零。当前图纸保持r2输入字节，不再修写，以便逐项核验其结论。

r2生成一个json围栏，内含schema=codist/review@2（并非codist/review@2围栏标签）。首次按专用围栏提取未找到，改为按json内schema识别；未改评审原文。
主会话只读纯API验证（不执行证据命令、不落注册产物）：
`py -3 -X utf8 -`，导入codist.review_schema.validate_report与codist.review_rubric.drawing_four；从codex-r2.md解析@2 JSON，以当前原图、scope.ac_refs与ARCH调用drawing_four(sandbox=False)。实际脚本exit0。
原始摘要：REPORT_SCHEMA_FINDINGS=[]；DRAWING_FOUR={ok:true,code:"",findings:[],covered:13个AC,alternatives:[AC-01,AC-05,AC-07,AC-08,AC-108],sandbox:false,legacy:false,n4:[]}；AC_VERDICTS={weak:5,strong:8}；SEMANTIC_CONCLUSION=fail；INPUT_HASH_MATCH=True。
这是现成纯合同函数的形状/声明检查，不是额外一次codist CLI调用，不计入4次CLI门禁；无文件写入。语义finding仍为P1×2/P2×5，不以ok:true覆盖fail，也未执行要求已注册制品的放行输入绑定。
三轴由主会话review_model.axes真实算出；r2如实注明使用提供的机器结果，未冒充独立再次调用。
@2的input带制品139351字节及SHA256、PRD/ARCH pin、rubric版本、9份材料hash；coverage四面存在，anchors=[]表示未直接评审讨论锚点，不伪造锚点覆盖。13 AC verdict完整，5条weak均给可执行未来命令/可核断言或why/judge/due。其余三类（PRD/ARCH/里程碑）rubric不在本次图纸复跑范围，未测试。

最终修改仍仅：E:\codist_run9\drawings\DRW-0001.md、E:\codist_run9\run\gates.log（只追加）、E:\codist_run9\docs\progress.md（只追加）、E:\codist_run9\reviews\DRW-0001.rev1.placeholder.json；F:\codist\dispatch\RUN9\下为获授权的回执、两轮题目和评审原文。
当前图纸SHA256=b5816a67ed0d340fb5c190693361296ed2522f7807ec7296aa0ff8d29427b6ff；drawings/REGISTRY.json entries=[]，E:\codist_run9\src与E:\codist_run9\tests均不存在。
未能证明：任何产品测试已存在/已跑、负例实际返回、修订候选门禁通过、注册放行、任务受理、开工条件或剩余债务清零。STOP不是验收通过。
