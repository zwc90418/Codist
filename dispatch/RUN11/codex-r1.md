**1. 总结与结论**

`verdict: fail`　｜　`P0: 0`　`P1: 3`　`P2: 3`　`P3: 3`

**注册、计数、哈希和本次代签均核对通过；不通过的是图纸的施工判据。** 26 个 PRD case 没有少，也没有把未跑的测试报成已跑。但至少两条接线负例不能按所写命令证明所写断言，18 个负例夹具目录没有明确的准备责任，且 T08 的红灯没有任务可以合法改绿。因此不能接受施工报告中“每条边真实返回所填拒绝码”的结论。这个 `fail` 不否定已经发生的 `drawing.validated`，也不是派工前终审。

本次仅做只读解析、源码对照和哈希复算；关键计数经两种独立解析方法交叉核对。未修改文件，未重跑 `codist` 注册门，未执行图纸中的测试、入口或接线命令。

**2. 四项核查**

| 维度 | 核对结果与证据 |
|---|---|
| **① 图纸忠实性** | `docs/plan.milestones.json:112` 的 M1 恰为 `REQ-01`–`REQ-09`、`REQ-101`；从 `prd/PRD-0001.rev1.json` 按这些 REQ 反查，恰得 `AC-01`–`AC-09`、`AC-101`、`AC-106`–`AC-108`，与 `drawings/DRW-0001.md:7` 及任务 `traces` 双向一致。13 个 AC 均由一个任务整领；26/26 个 case 的 `cmd` 和 `expect_exit` 在所属任务的 green 步逐字匹配，并绑定 `expected` 与 `done_when.evidence`。8 个任务均先 red（期望 1）后 green（期望 0）。24 条 wiring 有 24 条不同的负例命令、13 种码，**不是单一码灌水，但也不等于逐边正确**。`dispatch/DRW-0001/dry-run.md:3` 明示为作者自核；`reviews/DRW-0001.rev1.placeholder.json:7` 绑定同一完整哈希并明确是评审债务。两者均未冒称独立干跑、终审通过或开工许可。 |
| **② 证据链一致性** | `run/gates.log:1` 与 `run/calls/` 四份输出顺序一致：`list 2 → list 0 → full 2 → full 0`，共 **4 次、2 次非零**。从 `run/calls/01-list.out.txt:1` 按诊断行独立计数：`E_ARCH_STALE: 1`、`W_E2E_COVERS_DECLARED: 2`、`W_ARTIFACT_UNUSED_EXEMPT: 1`，**total=4，不是 4 个阻断错误**；与 `run/first-round.json:2` 及 `tool/src/codist/teaching.py:187` 的 `[EW]_[A-Z0-9_]+`、计数求和规则一致。图纸及快照复得 **8 任务、42 步（8 red／34 green）、17 交付物、34 条 machine 断言、10 REQ、13 AC、26 case、6 入口、24 接线、9 模块**，与 `docs/progress.md:8`、`F:\codist\dispatch\RUN11\worker-report.md:5` 所列数字无冲突。`F:\codist\dispatch\RUN11\receipt.md:26` 列出更新旧干跑记录以绑定本稿；同文件第 34 行列出校验器同步更新 `ledger/HEAD.json`，两项均未漏报。旧稿具体字节不在本次证据内，不把回执对旧稿的描述当作独立复算。 |
| **③ M8 教学缺口** | 所报三项均成立，但有两个限定：`docs/WORKER.md:128` **已写**完整哈希与时间绑定，漏掉的是 M8 小节里的**首次注册前八位判据**；`E_TECH_SUBSET` 除句首名字提取外，还接受**完整选型字符串匹配**。ADR 同版误报有首轮输出及源码双重支持。另发现缺签提示只示范 `operator`，容易把代理签署教成亲签。相反，`plugins/codist/skills/codist-drawing/SKILL.md:109` 已明确写出“码在闭集不等于该边会返回它”，第 113 行也要求核实 `covers`；本轮的接线问题不能归因于教学完全没写。 |
| **④ 代签授权** | `drawings/DRW-0001.md:3243` 的 `by` 为 `supervisor`，`at` 为 **2026-11-24 16:34:30 +08:00**，`capability_ref` 解码后与题给授权原文逐字相同，包括路径、空格和句末标点。`run/calls/03-full-unsigned.out.txt:7` 先报 `E_CONFIRMATION_MISSING`；第 4 次 `full` 才成功。`ledger/current.jsonl:5` 注册于 **16:34:30.393 +08:00**，与签署时间同秒。所审账本中 RUN11 只新增该图 rev1 的验证事件；未发现本轮给其他制品代签或使用 `by: "operator"`。历史 ARCH 签名属于更早的 seq 3，不是本轮代签。 |

**哈希复算：**按 `tool/src/codist/declarations.py:110` 去掉顶层 `confirmation` 后规范化，所得 `drawing_hash` 为 `13a1d16d9e6c7aa0ae35835a63e7e7af56694d9444e29d144c7e670e96d6a346`，与签名、干跑、占位、`drawings/REGISTRY.json:1`、快照、账本 seq 5 和两份报告一致。`drawings/DRW-0001.rev1.json` 的**原始字节** SHA-256 为 `43be2a532e61e705572e605ace89c3bda0c9deb7e77d95377243eb6932947d36`，等于 seq 5 的 `json_hash`。PRD、ARCH 的内容 pin 也分别与注册事实相符；账本 5 条事件的自身哈希、前链及 `ledger/HEAD.json:1` 均相合。

**3. Findings**

| severity | locus | detail | fix |
|---|---|---|---|
| **P1** | `drawings/DRW-0001.md:560`、`drawings/DRW-0001.md:665` | **负例与命令不相符。** W-17 预期锁忙 `E_LEDGER_BUSY` 退出 **4**，冻结 CLI 的 `LedgerBusy` 分支明确退出 **2**（`tool/src/codist/ledger.py:98`）；名为 `locked_ledger` 的目录也不能代替实际持有 OS 锁的另一写者。W-24 声称拒绝 `UPDATE`／多语句，但命令只传 `view --tier 1 --root …`，该入口只接收 tier 和 root（`tool/src/codist/ledger.py:76`），没有提交所称查询。这不是测试未跑导致的未知，而是按所写步骤不能证明所述行为。 | W-17 明确退出码合同，并由隔离夹具真实持锁；W-24 经实际查询接口提交非法语句，断言拒绝及无副作用。把报告里的“真实返回”改为证据实际支持的表述。 |
| **P1** | `drawings/DRW-0001.md:2710` | 负例命令引用 **19 个**不同的 `--root` 目录，任务只声明创建 `tests/fixtures/m1_ledger`。其余 **18 个**没有明确的准备者或生成步骤。故意缺失的场景可以不建目录，但坏封套、超限 payload、损坏链等需要构造内容；仅换目录名可能先命中“账本不存在”，根本到不了目标分支。 | 给负例指定准备任务或统一夹具生成器，区分“故意不存在”和“存在但损坏”，并说明重置、持锁与清理条件。 |
| **P1** | `drawings/DRW-0001.md:2795`、`drawings/DRW-0001.md:3160` | **T08 的红灯没有可执行的改绿路径。** T07 已拥有并交付 `ledger#cmd_view`；T08 却要求先观察该实现尚不能拒绝 UPDATE／多语句，再直接运行应绿的 AC-08。T08 只声明创建测试文件，且明禁修改 T07 的 CLI 核心。若 T07 已实现该行为，指定 red 不应红；若未实现，T08 无权修复。 | 将 red、查询实现和首次 green 放在同一有实现权限的任务，后续集成只复验；保留 AC-08 单一归属及两个原始 case。 |
| **P2** | `drawings/DRW-0001.md:271`、`drawings/DRW-0001.md:291` | EP-04、EP-05 的 `e2e.covers` 复用 T05、T06 **在 CLI 由 T07 创建前就必须通过**的下层测试。同一命令在 T08 再绿，不能据此推出它经过了新 CLI。两条 `W_E2E_COVERS_DECLARED` 被诚实保留，但覆盖关系仍未证明。 | 保留下层 AC 测试；在 T07 之后新增隔离的 CLI 集成测试，实际调用 rotate／recover 并检查状态差异。 |
| **P2** | `tool/src/codist/drawing_schema.py:76`、`tool/src/codist/slice_digest.py:239`、`run/calls/01-list.out.txt:1` | 图纸 ADR 强制三位，而 `arch/ARCH-0001.md:1588` 起使用两位 `ADR-01`–`ADR-05`。切片按字符串精确查找，订阅缺项即不能证明等价；首轮实际显示 **rev1 对 rev1**，下一行 `fix` 却称“ARCH 已升版”。最终省略可选字段解决了注册阻断，没有解决编号合同冲突。 | 统一编号或定义显式兼容映射；诊断区分“订阅不存在”与“上游升版”。不要建议对同一 rev 盲目重钉。 |
| **P2** | `docs/DRAWING-CODES.md:143`、`run/calls/03-full-unsigned.out.txt:7` | **额外教学缺口：**缺签诊断承认 supervisor 可代签，但紧随的修复示例只教填 `by:"operator"`。而 `tool/src/codist/drawing_schema.py:742` 对 supervisor 只检查授权引用非空，机器通过不等于授权逐字、对象和范围合规。**本轮签名本身合规。** | 缺签提示分列本人签署与有明确授权的代理签署；提示代理人核对对象、revision、时区及授权原文，不得照抄 operator 身份。 |
| **P3** | `docs/WORKER.md:179`、`tool/src/codist/drawing_relations.py:295` | M8 小节列了结论、清单、处置表，却没说首次注册时还检查记录文本是否包含当前 `drawing_hash` 前八位，比较不区分大小写。不是整份手册都没讲哈希。 | 在 M8 小节交叉引用第 128 行，并建议始终写完整哈希。 |
| **P3** | `docs/DRAWING-CODES.md:486`、`tool/src/codist/drawing_checks.py:1235` | `E_TECH_SUBSET` 的公开说明没有写清提取边界：完整字符串可匹配；提取简称时只认句首拉丁名字和显式分隔列表，空格后的说明文字不会自动成为已选库名。 | 增加完整字符串、显式列表、空格后说明文字各一例。 |
| **P3** | `drawings/DRW-0001.md:31`、`drawings/DRW-0001.md:893`、`F:\codist\dispatch\RUN11\receipt.md:13` | 图纸正文和回执均称 ADR 不兼容的处理保留在“正文与 `DEC-01`”；实际只有正文记录了这项处理。`DEC-01` 决定的是 `--root`、高水位常量及延后配置解析，不是 ADR 编号。 | 更正交叉引用；若需机器可追溯，后续升版时另设专属决定，不要改写已注册 rev1。 |