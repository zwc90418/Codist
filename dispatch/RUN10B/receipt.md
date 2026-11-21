# RUN10B 回执

状态：图纸注册已完成；指定两轮独立只读评审未完成。STATUS: done 仅按派工要求标识本次交付回执，不能解释为所有要求达成。

## 门禁逐条证据

命令均在 E:\codist_run10b 执行。每次调用均追加 E:\codist_run10b\run\gates.log；历史行未改写。完整输出按调用段追加于 E:\codist_run10b\docs\progress.md。

1. RUN10B | .\plugins\codist\bin\codist.cmd next | exit=0 | codes=
2. RUN10B | .\plugins\codist\bin\codist.cmd drawing check drawings/DRW-0001.md --stage list | exit=2 | codes=E_CHECKLIST_MISSING,E_CHECKLIST_MISSING,E_CHECKLIST_MISSING,E_CHECKLIST_MISSING,E_CHECKLIST_MISSING,E_CHECKLIST_MISSING,E_CHECKLIST_MISSING,E_CHECKLIST_MISSING
3. RUN10B | .\plugins\codist\bin\codist.cmd drawing check drawings/DRW-0001.md --stage list | exit=0 | codes=
4. RUN10B | .\plugins\codist\bin\codist.cmd drawing check drawings/DRW-0001.md | exit=2 | codes=E_PLACEHOLDER_SHAPE,E_CONFIRMATION_MISSING
5. RUN10B | .\plugins\codist\bin\codist.cmd drawing check drawings/DRW-0001.md | exit=2 | codes=E_CONFIRMATION_STALE
6. RUN10B | .\plugins\codist\bin\codist.cmd drawing check drawings/DRW-0001.md | exit=0 | codes=

首轮 list：E_CHECKLIST_MISSING 64（管道编码将八问中文转成问号）、E_STEP_USES_LATER_ENTRYPOINT 11（verify 多旗标被归并为相同命令签名）、E_INTEGRATION_NOT_LAST 1（少 EP-08 e2e）。没有 E_STEP_INTENT、E_DONE_WHEN_NO_FAIL、E_STEP_CONSUMES_BEFORE_PRODUCE。
修复保持 8 任务、36 交付物、13 AC、26 case，不删断言；编码恢复；直接 CLI smoke 后移至集成，并保留原始命令；添加 EP-08 整模块 e2e，由 56 步增至 57 步。
full 1：E_PLACEHOLDER_SHAPE 1、E_CONFIRMATION_MISSING 1。前者为标题/负例语义编辑后占位 hash 未同步；同步真实内容 hash。后者才触发授权代签，先填 64 个零。
full 2：E_CONFIRMATION_STALE 1；工具报告当前 hash 1bb122b58d85f5b80b9e7a51032ac98a6b0b64f15d90f0c396839d1cb94a6260，按原值抄入并使用当时 +08:00 时间。
full 3：exit=0；E=0；W_E2E_COVERS_DECLARED 8、W_WIRING_NEGATIVE_REUSED 4、W_ARTIFACT_UNUSED_EXEMPT 5。17 条 warning 未删除或伪装已处理。

门禁总数用日志行统计为 6，退出序列 0/2/0/2/2/0，故非零 3；full 退出序列 2/2/0，共 3 次，低于 5 次总预算。Python launch/文件检查/评审 CLI 不是 codist 门禁，未混入总数。没有同一 E 码连续三次失败。

## 注册事实和独立复算

E:\codist_run10b\drawings\REGISTRY.json：DRW-0001 rev1，hash 如上，at=2026-11-21T13:18:15.791Z。
E:\codist_run10b\ledger\current.jsonl：唯一新增 drawing.validated，seq=5，validator=codist.drawing，object=DRW-0001 rev1；没有创建其它事件。
E:\codist_run10b\drawings\DRW-0001.rev1.json 的 SHA256=13d9275cd30951a4e214d66528948cc96cb49f34c6b76f61b3d8b42f809a2c10，与事件 json_hash 一致。
图纸 hash 分别用工具 drawing_hash 与标准库 json.dumps(sort_keys=True,separators=(',',':'),ensure_ascii=False) 去 confirmation 后 SHA256 复算，两者和 registry/签名完全一致。
PRD pin：PRD-0001 rev1 / 3c7c986fa938cfdf24d1c4851f981ef0fa876458c247a948362b0deba75758c1；来自 E:\codist_run10b\prd\REGISTRY.json 及里程碑产物。
ARCH pin：ARCH-0001 rev1 / 179719de4b87b2703902eae25473a3b8a268e8dba7e572a0ccf73b8edf79c828；来自已注册 ARCH 和 E:\codist_run10b\docs\plan.milestones.json。
M1 scope 10 REQ / 13 AC；逐个 AC 从 PRD 取 2 case，13×2=26；另按任务步骤查命令、expect_exit、AC/case 点名为 26/26。计数 sum：8 任务、57 步、36 交付物；8 red +49 green =57。
review_model.axes('.', 'drawing', 'drawings/DRW-0001.md') 返回 type=drawing, mode=baseline, stage=已出图未开工；check_axes 返回 []。只读调用，PYTHONDONTWRITEBYTECODE=1。

## 教学与边界

S-01 阅读路径：E:\codist_run10b\plugins\codist\skills\codist-drawing\SKILL.md 的当前 @7 必读判据，另读 router、flow、E:\codist_run10b\docs\DRAWING-CODES.md。red 真测试、case 点名、同任务消费顺序和 covers 形状均直接帮助；未说明的 verify 签名合并使首轮多报 11 条，按真入口保留并后移集成，不改工具。
S-02 阅读 E:\codist_run10b\plugins\codist\skills\codist-review\SKILL.md 的三轴教学；实际使用机器函数及核对函数，没有将 mode/stage 当手填判断。评审渠道失败，因此不能声称它已帮助产出一份独立合格报告。
本段未读到 M7 增量（未读 worker/*.md 或 docs/WORKER.md）。
负例码按被测边界选择而非统一 E_FIELD_MISSING；14 边分布：E_SEGMENT_TAMPERED 6、E_CAPABILITY 4、E_CMD_NOT_PORTABLE 2、E_LEDGER_BUSY 1、E_HEAD_MISMATCH 1。代码未实现，不能证明运行时真返回这些码。没有因码表拒绝真实账本码而更换为通用码。
所有 invoke 保持实际产品模块入口。covers 是声明而非执行；复用负例和末端产物豁免均有 warning。没有删步骤/交付物/case、改 red 为 green 或填全强 ac_verdicts；尚无独立 ac_verdicts。

## 评审尝试

第一轮完整任务和失败原文在本派工目录 review-task-r1.md、codex-r1.md。codex.ps1 因执行策略失败；codex.cmd 因 in-process app-server 拒绝访问 exit=1。没有更改系统策略。
第二轮 review-task-r2.md 与 codex-r2.md 记录同类 CLI 拒绝访问 exit=1。各轮尝试独立无历史 gpt-6.1-sol/high 替代；任务消息被网关省略，代理未读文件、未做评审。不是 CLI 成功。最终 P0/P1/P2 未判定；不能核销 placeholder，也不能声称独立终审通过。

## 改动清单

手写：E:\codist_run10b\drawings\DRW-0001.md；追加 E:\codist_run10b\run\gates.log、E:\codist_run10b\docs\progress.md；注册债务 E:\codist_run10b\reviews\DRW-0001.rev1.placeholder.json。
工具独占生成/更新：E:\codist_run10b\drawings\DRW-0001.rev1.json、E:\codist_run10b\drawings\REGISTRY.json、E:\codist_run10b\ledger\current.jsonl 的 drawing.validated 一条，以及账本缓存 E:\codist_run10b\ledger\HEAD.json / 锁 E:\codist_run10b\ledger\.lock。这些额外副产物是正常注册输出，未手写。
按授权外写：本派工目录 worker-report.md、receipt.md、review-task-r1.md、review-task-r2.md、codex-r1.md、codex-r2.md。未更改 PRD/ARCH、工具、skill、码表；E:\codist_run10b\src 和 tests 仍不存在。

## 未能证明

两轮独立评审成功及最终 P0/P1/P2 数；26 case 的运行结果与每条负例实际返回；CLI covers 的实际覆盖；运行时跨平台/锁/性能；终审与开工许可；M7 worker 运行时教学效果。此回执不替代这些证据。

## 授权代签原文

{
  "confirmation": {
    "by": "supervisor",
    "at": "2026-11-21T21:18:14.018+08:00",
    "drawing_hash": "1bb122b58d85f5b80b9e7a51032ac98a6b0b64f15d90f0c396839d1cb94a6260",
    "capability_ref": "operator 2026-11-21 在本会话明确授权：冷启动实验由 supervisor 代签；范围仅 E:\\codist_run10b 的 DRW-0001 rev1 confirmation。不代表 operator 亲签、独立终审 pass 或开工许可。"
  }
}

作者自检仍不能替代独立评审：verify/plan 入口与部分深层 API 的关系目前按合同设计，尚无执行证据；需独立核对这些 wiring 是否确为调用链而非结果验证关系。不得把静态门禁允许这些声明理解成语义真实性已证实。
