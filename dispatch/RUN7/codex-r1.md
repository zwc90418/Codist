未发现把未运行测试写成已运行、篡改 red/green 或删除原始 case 的证据；但存在会误导施工的 wiring 问题。全程只读，未修改文件、未运行测试套件或 `codist drawing check`。

**1. 图纸是否忠实**

核对了全部 13 条 AC、26 个 case：每条 AC 恰由一个任务认领，原始 case 命令及 `expect_exit=0` 均保留在对应 green 步骤，64 个步骤均列入所在任务的 `done_when.evidence`。

抽查 [T01 步骤](/E:/codist_run7/drawings/DRW-0001.md:584)：red 明写“先写并运行”，预期 `AssertionError`、退出 1；随后 c1/c2 分别 green、退出 0。[done_when.fail](/E:/codist_run7/drawings/DRW-0001.md:730) 明确排除导入失败、缺文件和只跑 c1。这与 [dry-run 自述](/E:/codist_run7/dispatch/DRW-0001/dry-run.md:11)、[本轮执行边界](/E:/codist_run7/docs/progress.md:378) 一致，属于计划判据，没有冒充执行收据。

- **P1-01：wiring 负例与被证明的边错配。**  
  [W-07/W-08](/E:/codist_run7/drawings/DRW-0001.md:461) 的目标都是 `ledger_store#rotate_segment`，负例却分别运行 `ledger read` 和 `ledger query UPDATE`；[W-12](/E:/codist_run7/drawings/DRW-0001.md:536) 的目标是 `query_rows`，负例却是 append 缺字段。它们不能据此证明轮转或查询边的拒绝行为。不同命令字符串通过静态检查，不代表负例有区分能力；码表缺口也不能解释这种错配。

- **P1-02：11 个负例夹具没有生产声明。**  
  例如 [W-01](/E:/codist_run7/drawings/DRW-0001.md:380) 使用 `tests/fixtures/missing_hash.json`。全图 `tasks[*].declarations.created`、交付物和步骤均未声明这些夹具的生产者；[T01 创建清单](/E:/codist_run7/drawings/DRW-0001.md:868) 仅列源码和测试文件。问题不是现在尚未实现，而是施工计划本身缺少夹具交付安排，未来执行可能只能证明“文件不存在”。

- **P2-01：`expected.run` 与其断言范围不匹配。**  
  [T07 expected](/E:/codist_run7/drawings/DRW-0001.md:2272) 用 `C-16` 证明 AC-101 写锁行为，但 [C-16](/E:/codist_run7/drawings/DRW-0001.md:2169) 运行的是只读查询测试。T01–T04 也有单个末尾模块命令承载多个 AC 断言的问题。正确 case 仍在 `done_when` 中，因此不是删断言，但应修正证明关系。

**2. 日志与报告是否一致**

当前注册制品相互一致：

- 重算图纸内容哈希为 `5e8d6a8d…dfbc4eb`，与注册表、placeholder、dry-run 和 [账本 seq 5](/E:/codist_run7/ledger/current.jsonl:5) 一致。
- 图纸 JSON 字节 SHA-256 为 `677a7870…435d587`，匹配 seq 5 的 `payload.json_hash`；内容与图纸按合同排序后的投影一致。
- PRD 机器块与注册快照一致，重算内容哈希匹配登记值；ARCH 工作稿与 rev1 快照字节完全一致。
- 账本五条事件的自身哈希及前后链接均匹配。

这些检查**没有发现手改造成的不一致痕迹**；它们不能独立证明文件历史上从未被人工编辑。

- **P2-02：三次门禁只有补注，缺少对应自动调用记录。**  
  [gates.log 第 64–66 行](/E:/codist_run7/run/gates.log:64) 全部标明 `DRAWING_CHECK_ANNOTATION (not an invocation)`。其中 list 的 `2 → 0`、full 的 `0`，以及错误计数，与 [progress](/E:/codist_run7/docs/progress.md:376) 一致；但不能将这些补注当作独立自动调用凭证。注册制品支持最终已登记，首次失败的原始输出及修订过程仍缺独立佐证。

- **P2-03：progress 的当前状态与最新登记矛盾。**  
  [总览](/E:/codist_run7/docs/progress.md:14) 仍写 M1“无图／未出图”，[旧记录](/E:/codist_run7/docs/progress.md:361) 仍残留 rev1、8 任务、`@6`；最新 RUN7 段则是 7 任务、`@7`、已注册。旧内容应明确标为历史，当前总览应与登记事实一致。

**3. skill 的 @7 教学缺口与合同问题**

- **P1-03：wiring 错误码闭集排除了真实账本业务码，无法忠实表达相应负例。**  
  [检查器](/E:/codist_run7/tool/src/codist/drawing_checks.py:1624) 只接受 `DRAWING_CODES`；`E_CAPABILITY`、`E_HEAD_MISMATCH`、`E_SEGMENT_TAMPERED` 在独立的 [LEDGER_CODES](/E:/codist_run7/tool/src/codist/ledger_codes.py:5) 中；`E_LEDGER_SCHEMA` 又属于 [OTHER_CODES](/E:/codist_run7/tool/src/codist/drawing_codes.py:660)，也不被接受。  
  具体卡点是 `architecture.wiring[*].negative.error_code`：忠实填写这些码会触发 `E_WIRING_NEGATIVE_CODE_UNKNOWN`。缺的是业务码注册／引用机制。[§8.22](/E:/codist_run7/docs/DRAWING-CODES.md:375) 同时要求“真实返回”及“闭集内”，没有提供可行出口。全图统一改成 `E_FIELD_MISSING` 并不解决真实性；例如 [W-04](/E:/codist_run7/drawings/DRW-0001.md:419) 描述断号，[W-13](/E:/codist_run7/drawings/DRW-0001.md:554) 描述未知类型，都不是 dry-run 所概括的“缺字段被拒”。

- **P2-04：缺少产品 CLI 与测试命令关联的教学；作者的“必须改入口”判断过强。**  
  [skill](/E:/codist_run7/plugins/codist/skills/codist-flow/SKILL.md:142) 已明确要求 unittest/tests 探针、非零退出码、断言 token；[示例说明](/E:/codist_run7/plugins/codist/skills/codist-flow/SKILL.md:167) 也要求真实调用边。这三条没有漏教。  
  真正遗漏的是：[`_endpoint_commands`](/E:/codist_run7/tool/src/codist/drawing_checks.py:403) 同时读取 `invoke` **和 `e2e.cmd`**。可以保留产品 CLI 的 `invoke`，让 red 匹配 e2e 测试命令。因此 [progress 的入口解释](/E:/codist_run7/docs/progress.md:381) 不是合同强制结果；应补充这种关联示例，而非宣称诚实 CLI 图无法表达。

- **P2-05：§8.21 对测试方法存在性的说明落后于实现。**  
  [文档](/E:/codist_run7/docs/DRAWING-CODES.md:359) 无条件写“测试方法必须在文件里按 AST 真实存在”；[实现](/E:/codist_run7/tool/src/codist/drawing_checks.py:1132) 明确只检查已存在文件，允许本图 `created` 覆盖的尚未创建文件延后证明。遗漏此例外会误导冷启动作者为注册而提前写实现。

- **P3：case 点名规则已教清楚，整类 red 示例可以补充。**  
  [skill](/E:/codist_run7/plugins/codist/skills/codist-flow/SKILL.md:150) 与 [§8.22](/E:/codist_run7/docs/DRAWING-CODES.md:378) 已说明 `AC-xx/cN`、本任务认领及逐 case 覆盖。检查器不限制点名步骤必须 green，所以“red 整类点名两 case，再 green 分别执行”合法；本图也确实逐 case 保留了 green。缺完整示例属于教学改进，不是漏掉必需判据，更不表示 case 已执行。

**结论：`fail`。P0：0；P1：3；P2：5。**