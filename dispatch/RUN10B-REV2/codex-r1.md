**复审结论：rev2 在图纸层面修掉了 rev1 的 1 项 P1 和 2 项 P2。本轮范围内残余 P0=0、P1=0、P2=0；另记 P3=1。** 这是对修订内容的静态结论，不是实现测试通过，也不是对冷启动成败的重新判定。

**1. P1：写入口与只读验链已分开**

| 接线 | rev2 图纸证据 | 冻结实现核对 |
|---|---|---|
| `W-05` | `EP-03` 是 `Ledger.append` API，接到 `ledger_store#append`，不再从 `verify --payload-limit` 出发。入口 `drawings/DRW-0001.md:271`；边 `drawings/DRW-0001.md:536`。 | `tool/src/codist/ledger_store.py:309` 是实际写入口，能力检查通过后才取写锁。 |
| `W-09` | `EP-05` 是直接轮转 API，接到 `ledger_store#rotate`。入口 `drawings/DRW-0001.md:319`；边 `drawings/DRW-0001.md:596`。 | 包装函数在 `tool/src/codist/ledger_store.py:492` 调用 `Ledger.rotate`；高水位是**下一次 append** 在持锁状态下触发轮转，见 `tool/src/codist/ledger_store.py:335`。 |
| `W-08`、`W-11` | `EP-02` 的 `verify --full` → `ledger#main` → `ledger_store#verify`。入口 `drawings/DRW-0001.md:237`；两条边分别在 `drawings/DRW-0001.md:581`、`drawings/DRW-0001.md:626`。结构读另走 `EP-04/W-07`，见 `drawings/DRW-0001.md:293`、`drawings/DRW-0001.md:566`。 | CLI 报告模式与全链模式分流，均不派发写操作，见 `tool/src/codist/ledger.py:65`；`events()` 只做结构读取，`verify()` 才验链并比较 HEAD，见 `tool/src/codist/ledger_store.py:147`、`tool/src/codist/ledger_store.py:173`。 |

正文 `drawings/DRW-0001.md:7` 与机器块一致，不再声称 verify 触发写。`EP-03`、`EP-05` 的可执行命令是驱动产品 API 的 unittest；这里确认的是**设计指定了正确调用者**，不是这些调用已经发生。

**2. P2-1：负例已能区分首拒点**

| 边 | 区分首拒点的证据 |
|---|---|
| `W-04` | `drawings/DRW-0001.md:524` 要求仅把合法 `system.recovered` 的 `head_seq` 改成字符串，随后**重算并断言 envelope hash 正确**。这样能越过 `tool/src/codist/ledger_core.py:955` 的哈希检查，在 `tool/src/codist/ledger_core.py:969` 进入 payload 校验。`ledger_shapes.violations` 首先检出字段错误，`validate_payload` 才抛出外层 `E_SEGMENT_TAMPERED`，见 `tool/src/codist/ledger_core.py:294`。坏 hash 由 `W-03` 单独验证，不再冒充形状证据。 |
| `W-11` | `drawings/DRW-0001.md:629` 指定**合法链、结构合法但 `last_hash` 与链尾不符的 HEAD**。首拒在 `Ledger.verify`，产品码 `E_HEAD_MISMATCH`、CLI 退出 2；不修 HEAD，不调用 fold。冻结拒绝点是 `tool/src/codist/ledger_store.py:182`。 |
| `W-14` | `drawings/DRW-0001.md:671` 已改成 `plan#main → plan_render#render`。非法 SQL 在 query 守卫首拒，要求 **render 调用次数为零**；另用合法查询断言实际进入 render。负例证明边**没走**，正例才证明边**走了**。 |
| `W-01/W-02` | `drawings/DRW-0001.md:476`、`drawings/DRW-0001.md:491` 将绝对路径或越级路径归给 `prepare_content → validate_content_paths`，要求首拒 `E_CMD_NOT_PORTABLE`，且不调用 `content_hash`、不产生摘要。合法输入另走 `W-16`，见 `drawings/DRW-0001.md:701`。这是**新增路径合同**，不是冻结纯哈希函数 `tool/src/codist/canonical.py:41` 已具备的行为。 |

所以 rev2 不只是把错误码填进闭集：它写清了输入如何绕过前置检查、谁先拒绝，以及哪个后续调用不得发生。路径守卫和 SQL 守卫仍待实现。

**3. P2-2：消费者归属已修正**

`plan#main` 只列 `ledger_store#events`、`plan_model#fold`、`plan_model#query`、`plan_render#render` 四个产品依赖，见 `drawings/DRW-0001.md:3232`。append、写锁、早期测试文件都不在其中。T08 的 `C-08-10`、`C-08-12`、`C-08-14` 分别运行写权限、读取、轮转测试，见 `drawings/DRW-0001.md:3072`、`drawings/DRW-0001.md:3094`、`drawings/DRW-0001.md:3116`。逐项核对后，13 个测试交付物声明的正反选择器，都有本任务内晚于生产步的 unittest 消费者。

`not_consumed` 从 **5 降为 0**。query/render 已有图内消费者，故不再豁免；最终测试产物也有运行步骤消费。本版没有需要靠具名理由保留的末端豁免，也没有把消费者重新硬塞给 `plan#main`。

**4. 注册与完整性**

- **身份一致。** 从 Markdown 机器块去掉 `confirmation` 后复算，得到 `(DRW-0001, 2, c118e67759fe7f074c967d742e8ea7880cb2b3994c10fd613d8374ad0e552675)`。与 `drawings/REGISTRY.json:1`、`drawings/DRW-0001.rev2.json:1`、`reviews/DRW-0001.rev2.placeholder.json:3`、`drawings/DRW-0001.md:3474` 的 supervisor 确认，以及 `ledger/current.jsonl:6` 的 `drawing.validated` 一致。rev1 的 seq5 仍在。
- **快照与副本一致。** rev2 快照原始字节 SHA-256 为 `342eb986035c5512423dca107027b96ea98b976c22c42365d5b585e8aba6b2c6`，等于 seq6 的 `json_hash`。派发目录的候选 Markdown 与注册工作稿逐字节相同，两个 `gates.log` 副本也相同。
- **26/26 原 case 保留。** 以 PRD 原 case 为基准，分别匹配 rev1、rev2：同一认领任务、同一步骤 ID、原命令字符串、原 `expect_exit`，且 `expect` 明确点名对应 `AC-xx/cN`；每条恰有一个匹配的 green 步骤。用第二种解析方式复数，仍为 **26 条、0 差异**。
- **未以增项换删项。** 两版均为 **8 任务、36 交付物、13 AC**。原 57 步的命令、退出码与 red/green 意图均保留；rev2 为 **58 步＝8 red＋50 green**。唯一新增 `C-08-20` 是合法 `SELECT 1` CLI smoke，见 `drawings/DRW-0001.md:3178`；它不替代依赖联接、拒绝或无副作用的原 case。

**5. 门禁与残余风险**

`run/gates.log:70` 起的本轮记录是 **list 退出 2 → list 退出 0 → full 退出 0**。对照最终图纸与 rev1，`W-01` 至 `W-14` 的 ID 均保留，错误端点被改接，另增 `W-15` 至 `W-18`；SQL 入口也有 `C-08-20` 的直接调用。未见靠删边消掉 `E_WIRING_UNWALKED`。8 个 red 都仍要求在具名行为断言上失败，退出 1；导入失败、零测试不算红灯，见 `drawings/DRW-0001.md:5`。未见靠退化 red/green 消掉 `E_STEP_INTENT`。最终仍有 covers、顺序两类声明性告警；它们不是运行证据。

**P3 ×1：`W-05` 的拒绝 fixture 应明确低于轮转高水位。** `drawings/DRW-0001.md:539` 同时要求“不轮转”并允许写入 `capability.denied` 审计事件。冻结实现确实通过另一次 append 写审计，见 `tool/src/codist/ledger_store.py:412`；若 fixture 已到高水位，这次审计 append 本身可能触发轮转。将 fixture 明定为“健康且低于高水位”，即可让该负例只测能力首拒，不改变 P1/P2 判定。rev1 关于教学与旧回执归因的历史 P3 不属于本轮图纸修订范围。

本次**没有跑测试套件，没有运行 RUN10B、冷启动或 `codist` 门禁，没有修改任何文件、注册表或账本**。

**rev2 可以作为“在图纸层面修掉 P1/P2 的样本”；要作为实现通过或可开工样本，仍缺真实测试执行证据，以及核销 M8 placeholder 的派工前正式终审。**