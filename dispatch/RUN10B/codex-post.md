**fail｜P0=0，P1=1，P2=2，P3=1。** 这是督导发起的**事后独立只读复核**。`DRW-0001` rev1 注册成立；`fail` 判的是图纸把结果验证写成真实调用边，以及由此产生的负例和消费证据问题。它不撤销注册，也不回填 worker 的两轮评审。

**1. 注册成立，代签没有冒充 operator。**  
`ledger/current.jsonl:5` 是 `codist.drawing` 以 `validator` 身份写入的 `drawing.validated`。其 `(drawing_id, revision, drawing_hash)` 与 `drawings/REGISTRY.json:1`、`drawings/DRW-0001.rev1.json:1` 一致：`DRW-0001`、`1`、`1bb122b58d85f5b80b9e7a51032ac98a6b0b64f15d90f0c396839d1cb94a6260`。我从 Markdown 机器块去掉 `confirmation` 后独立复算，得到同一哈希；对 rev1 快照的**原始字节**另算 SHA-256，得到 `13d9275cd30951a4e214d66528948cc96cb49f34c6b76f61b3d8b42f809a2c10`，等于 seq5 的 `json_hash`。PRD、ARCH 内容复算也分别与 `prd/REGISTRY.json:1`、`ledger/current.jsonl:3` 和图纸中的 pin 一致。

`drawings/DRW-0001.md:3344` 的 `by` 是 `supervisor`，签的是上述内容哈希；`capability_ref` 明限 `E:\codist_run10b`、`DRW-0001`、rev1、`confirmation`，明确排除 operator 亲签、独立终审和开工许可。未见范围外使用。所给材料能核对**代签声明及其范围**，不是 operator 会话授权的独立逐字记录。

**2. 未见删证据或虚报执行，但接线并非全部忠实。**  
`drawings/DRW-0001.md:3` 明确把 red、green、退出码和断言写为未来行为。八个任务各保留一个 `unittest` 红步，预期退出 1、点名 `test_invalid_rejected`，并在本任务用同一命令预期转绿；没有把未跑测试写成已跑。最终规模、原始 case 和门禁记录没有显示以删减换过门。没有首轮完整图纸快照，因此“首轮至末轮逐步零删除”不能做逐字差分证明；可核的是最终保留项、首轮错误位置及回执所记的 56→57 步。

14 条接线用了五种负例码：`E_SEGMENT_TAMPERED` 6、`E_CAPABILITY` 4、`E_CMD_NOT_PORTABLE` 2、`E_LEDGER_BUSY` 1、`E_HEAD_MISMATCH` 1。不是统一填码，也不能判为 14 条均会真实返回：例如锁忙码有冻结参照支持（`tool/src/codist/ledger_store.py:458`），但坏 HEAD 的码归于验链边界，不归于纯 `fold`。`not_consumed` 仅 5/36，全部在 T08，不是全图大面积豁免；其中已有图内消费者的项仍被豁免，见第 7 项。

**3. 规模相符，26/26 逐条保留。**  
我分别用两种解析方式，对 `prd/PRD-0001.md:1634` 起的验收块和 `drawings/DRW-0001.md:548` 起的任务块做匹配。口径是：**同一认领任务、同一条步骤、命令字符串相等、`expect_exit` 相等、`expect` 含完整 `AC-xx/cN`**；不是全图搜到命令就算。结果为 **8 任务、57 步（8 red / 49 green）、36 交付物、13 个不同 AC、26 个不同 case**。下表每对步号依次为 `c1/c2`，26 条原始命令的期望退出码均为 0；负例的 0 表示 unittest 内部拒绝断言应成立。

| 任务 | 步数 / 交付物 | AC → 本任务 `c1/c2` 步号 |
|---|---:|---|
| T01 | 4 / 5 | AC-09 → 02/03 |
| T02 | 6 / 6 | AC-02 → 02/03；AC-106 → 04/05 |
| T03 | 8 / 6 | AC-03 → 02/03；AC-04 → 04/05；AC-101 → 06/07 |
| T04 | 4 / 3 | AC-07 → 02/03 |
| T05 | 6 / 3 | AC-05 → 02/03；AC-107 → 04/05 |
| T06 | 6 / 4 | AC-06 → 02/03；AC-108 → 04/05 |
| T07 | 4 / 3 | AC-01 → 02/03 |
| T08 | 19 / 6 | AC-08 → 02/03 |

**4. 首轮 76 条属实；八问恢复了原形，没有改题。**  
按 `docs/progress.md:373` 的首轮完整输出，只数以 `E_` 开头的诊断，两种计数均得 **64 `E_CHECKLIST_MISSING` + 11 `E_STEP_USES_LATER_ENTRYPOINT` + 1 `E_INTEGRATION_NOT_LAST` = 76**。`run/gates.log:65` 只摘了前八个码，不能拿它代替完整输出。首轮原文可见 `属主` 实收 `??`、`错误码` 实收 `???`；最后一条错误明确是 T08 缺 EP-08 的 e2e，不是 T08 排在别的任务之前（`docs/progress.md:524`）。

最终八组 checklist 均为八个 `{"q","ref"}` 对象，`q` 逐字逐序都是 **属主、错误码、顺序、幂等、锁、配置、确定性、证据**。首组见 `drawings/DRW-0001.md:764`，末组见 `drawings/DRW-0001.md:3283`，与 `plugins/codist/skills/codist-drawing/SKILL.md:48` 一致。六次门禁退出序列是 `0/2/0/2/2/0`；最后 full 为 0，但留下 **8 条 covers 声明、4 条负例复用、5 条末端豁免**，不是零告警。

**5. S-01 有使用痕迹；S-02 的机器值可重现，历史调用与本次调用要分开。**  
S-01 的 red 命令和断言、逐 case 点名、生产步 `run.id`、规范 covers 命令均可在图中核对，与 `plugins/codist/skills/codist-drawing/SKILL.md:103` 相符。首轮未报 `E_STEP_INTENT`、`E_DONE_WHEN_NO_FAIL`、`E_STEP_CONSUMES_BEFORE_PRODUCE`、`E_AC_CASE_UNPROVEN` 或 `E_E2E_MISMATCH`。但本图没有步骤级 `consumes`，所以零消费顺序错误不能证明作者实际走过了该判据的全部分支；8 条 covers 也只是声明。可以说本轮在这些形状上少踩门，不能单凭本轮证明教学的因果效果。

11 条后置入口错误中，**10 条是 `ledger verify` 家族，1 条是 T07/T08 的 `plan --stdout`**（`docs/progress.md:502`、`docs/progress.md:522`）。所以“11 条全由 verify 多旗标合并”不精确。工具取模块和首个非旗标 token，再遍历该签名的全部入口创建者（`tool/src/codist/drawing_relations.py:79`、`tool/src/codist/drawing_relations.py:128`）。**教学缺口**是 skill 说了“同签名”，却没有教这个归并规则和多创建者后果；**作者责任**是重复声明入口且早于后置创建者安排 smoke。把直接 CLI smoke 移到依赖齐全的 T08、补 EP-08 整模块 e2e，修了排序；没有因此修好调用边。

S-02 方面，`F:\codist\dispatch\RUN10B\receipt.md:33` 明记 worker 调用 `axes` 和 `check_axes`，`docs/progress.md:731` 记录结果；材料没有单列那次 Python 调用的原始命令和 stdout，故不能独立证明其历史执行过程。**本次我实际以 Python `-B` 只读调用了两函数**：`type=drawing`、`mode=baseline`、`stage=已出图未开工`，`previous_revisions=[]`，`check_axes=[]`。这不是手填三轴，也不表示两轮失败的评审代理曾调用它们。判据见 `plugins/codist/skills/codist-review/SKILL.md:44`。

**6. 两轮文件是附原文的失败记录，不是评审报告。**  
`F:\codist\dispatch\RUN10B\review-task-r1.md:7` 对应注册前任务，`F:\codist\dispatch\RUN10B\review-task-r2.md:7` 对应注册后复核。`F:\codist\dispatch\RUN10B\codex-r1.md:5` 保留 PowerShell 执行策略错误、`codex.cmd` 的 app-server 拒绝访问和替代代理未收到任务正文的回复；`F:\codist\dispatch\RUN10B\codex-r2.md:7` 保留第二次 `exit=1`、`os error 5` 和代理未审回复。它们是带说明的失败记录，**不是纯 stdout 文件，更不是带 findings 的成功输出**。`docs/progress.md:641`、`docs/progress.md:726` 与之相符；`worker-report.md:12` 和 `receipt.md:3` 没把未发生的评审写成发生。

冷启动口径应记：**尝试 2、完成 0；若 `review.rounds` 计有效轮次则为 0，若存有效报告列表则为空；P0/P1/P2/P3 均为未判定，不是四个零；无 `ac_verdicts`，placeholder 未核销。** 本文的分级只属于本次事后独立复核。

**7. 未结问题与可执行修法。** 以下按根因计数，不把同一问题涉及的每条边重复计数。

| 级别 | 路径与证据 | 修法 |
|---|---|---|
| **P1 ×1：把验证结果画成写入调用边** | `drawings/DRW-0001.md:7` 明说 T03 经 API 触发 append、T05 经 append 触发轮转，verify 只验证结果；但 W-05 在 `drawings/DRW-0001.md:395` 把 `verify --payload-limit` 接到 append，W-09 在 `drawings/DRW-0001.md:455` 把 `verify --full` 接到 rotate。W-08 在 `drawings/DRW-0001.md:440` 又写 `events → verify`，与图纸自身“读取不验链、另行 verify”及 `prd/PRD-0001.md:31` 冲突。冻结参照也明确 verify 只读（`tool/src/codist/ledger.py:17`、`tool/src/codist/ledger_store.py:147`）。 | 在**新 revision** 将读取、验链、append、轮转分开画：写侧从真实 API/授权写入口到锁及轮转；读侧 verify 只观察结果。每条 e2e 标明实际触发者和可观察结果，不能为了让图成立而让 verify 写账本。 |
| **P2 ×1：负例不能证明指定目标边** | W-04 用坏 hash 证明 `ledger_shapes#violations`（`drawings/DRW-0001.md:380`），但参照先在 `tool/src/codist/ledger_core.py:955` 拒绝，未到 payload 校验。W-11 把 `E_HEAD_MISMATCH` 归给纯 fold（`drawings/DRW-0001.md:485`），参照实际拒绝在 `tool/src/codist/ledger_store.py:182`。W-14 用非法 SQL 证明 `query → render`（`drawings/DRW-0001.md:530`）；正确拒绝查询时本就不应进入渲染。W-01/02 的 `E_CMD_NOT_PORTABLE` 也不能从冻结哈希函数推出（`tool/src/codist/canonical.py:41`）。 | 每条边写清输入、首先拒绝的组件、产品码、禁止发生的副作用。形状负例用**哈希正确而 payload 非法**的事件；坏 HEAD 放回验链侧；非法 SQL 断言不调用 render，另用合法查询验证 render；路径拒绝归给明确的路径合同入口。区分“未来新增合同”与“参照已经会返回”，保留原 26 case。 |
| **P2 ×1：T08 消费者归属失真** | `drawings/DRW-0001.md:2977` 把早期测试文件、写锁和 append 等集中列为只读 `plan#main` 的消费者输入；与此同时 W-13/W-14 已声明图内使用 query/render（`drawings/DRW-0001.md:515`、`drawings/DRW-0001.md:530`），二者仍以未来消费者为由豁免（`drawings/DRW-0001.md:3133`、`drawings/DRW-0001.md:3159`）。 | 将测试文件和集成输入归到真正运行它们的步骤；产品 API 只认真实依赖。在晚于生产步的集成步声明实际消费，对已有消费者的项取消豁免，只给确实没有图内消费者的末端产物保留具名理由。 |
| **P3 ×1：签名教学与回执归因不精确** | `plugins/codist/skills/codist-drawing/SKILL.md:82` 未展开归并键；`F:\codist\dispatch\RUN10B\receipt.md:16` 把 11 条统归 verify，而 `docs/progress.md:522` 点名的是 plan 入口。 | 下版 skill 加 `verify --schema/--full` 同键、`plan --stdout` 重复创建者两个例子；比较表记为 **10+1**，保留历史回执原文。 |

本次**没有跑测试套件，没有执行会写盘的 codist 命令，没有修改文件、图纸、registry 或账本**；哈希、计数、匹配和三轴调用均为只读核对。

**这份图纸可以作为“已注册样本”用于 RUN9/RUN10 对比，但不能作为“冷启动自评审通过”或“可开工”样本：前者历史上缺两轮有效报告，后者仍缺新修订对接线、负例和消费问题的修正及相应终审。**