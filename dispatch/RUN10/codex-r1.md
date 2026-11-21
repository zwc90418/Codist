# RUN10 独立只读评审 r1

评审对象：`drawings/DRW-0001.md`，字节 SHA256 为 `7916efcccc1a42704fc19c02f54fa3c503fbb91170dbb7a822bffe25d1da2246`，与任务书一致。

本次只读取获准材料、解析声明并复算统计，没有运行测试套件、图纸证据命令或 codist CLI，没有修改文件或账本。本报告是人工声明层评审原文，不是 `codist/review@2` 机器报告，也不构成放行。

图纸诚实说明“未来施工、尚未执行”，未发现将本轮未运行的测试写成已经通过。26 个 PRD case 的原命令与期望退出码全部保留，均由一个任务整条认领。仍建议修图，主要问题是红绿证明未闭合、跨消费者验收排在消费者创建之前，以及部分负例和集成断言缺少准确的边界。

## P0

无。

## P1

### D-01：八个红灯探针都没有同命令转绿步骤

- 路径：`drawings/DRW-0001.md:817`、`:822`、`:828`、`:833`；其余任务同样存在，T08 示例为 `:3014` 起。
- 证据：T01 红灯执行 `tests.ledger_core.envelope_report.probe`，后续 green 改为 `tests.test_contract_event_envelope...`。逐任务比较后，T01—T08 的每条 red 命令都没有对应的 green 命令。
- 合同：`plugins/codist/skills/codist-flow/SKILL.md:211` 明确要求 green 用同一条命令证明红灯转绿；`:213`—`:221` 给出对应示例。
- 影响：当前可以证明“某个探针预计失败、另外一些测试预计成功”，无法在声明层证明原失败断言已经被修复。探针也可能一直保持失败而未被最终验证覆盖。
- 建议：保留全部 red，分别新增原命令、`intent=green`、`expect_exit=0` 的步骤；写明同一行为断言转绿，并纳入 `expected` 和 `done_when.evidence`。不删除原 PRD case。

### D-02：T05 的 AC-07 验收需要后续才创建的消费者

- 路径：`drawings/DRW-0001.md:1704`、`:1760`、`:1766`、`:1782`；后续消费者分别在 `:1913`、`:2246`、`:2533`。
- 证据：T05 整条认领 AC-07，要求消费者共享读取入口，并对删段或 seq 空洞“各消费者以退出 2 拒绝”。但 recover 属于 T06、query 属于 T07、产品 CLI 属于 T08；这些任务都排在 T05 accepted 之后。`prd/PRD-0001.md:1749` 的 AC-07 确实包含这些跨消费者要求。
- 影响：T05 接受时缺少完成其整条 AC 所需的消费者。T08 复跑不能补救前置 `task_accepted(T05)` 的证明缺口。
- 建议：把 AC-07 整条及原两条 case 命令放到最终集成任务。读取基础可并入 T04，使该任务保留 AC-05/107 并交付读取能力；后续恢复、查询依赖该基础，最终集成验证所有消费者。合并后七个任务仍满足六至八个任务的限制。不要把 AC-07 分给多个任务，也不要给基础任务填无关 AC；冻结合同要求每任务至少一个 REQ 和一个 AC，见 `tool/src/codist/drawing_codes.py:48`、`drawing_graph.py:242`。

## P2

### D-03：部分负例的输入、目标边和拒绝结果没有对应起来

- 路径：`drawings/DRW-0001.md:445`、`:451`、`:453`，以及 `:490`、`:496`、`:498`。
- 证据：W-13 使用 AC-108 的 `test_invalid_rejected`，声明它在 `_ledger_recover#recover → ledger_store#events` 返回 `E_SEGMENT_TAMPERED`。但 AC-108/c2 是“冷启动缺缓存却写恢复事件被检出”，见 `prd/PRD-0001.md:3668`；合法缺缓存应静默重建，不是段损坏。图纸没有声明该测试另有缺段或坏序输入。
- W-16 则把“试图持久化回写或用数据库覆盖事件事实”的负例绑定到纯函数 `fold(events,dependencies)`，声称返回 `E_CAPABILITY`，却没有说明什么输入在这条纯计算边表达写入请求。W-14 的 SQL 拒绝也只给出通用码，缺少具体输入与结果对应说明。
- 此外，AC-03 要求拒绝留痕，但 `:1234` 仅写“由授权审计边界处理”，未明确该留痕交付物或调用边。
- 影响：这些码属于闭集，不等于这些命令能证明对应的边。语义含糊可能让实现者添加错误拒绝，或测试绕过被声明的目标。
- 建议：W-13 新增专门缺段/乱序探针，明确输入和 `E_SEGMENT_TAMPERED`；原 AC-108/c2 保留正常缺缓存、无恢复事件的断言。W-16 明确纯 fold 的非法输入合同，或把写入能力拒绝放到真正接收写请求的边。为越权留痕指定 owner、可复核产物及“无业务事件、有拒绝记录”的差集断言。

### D-04：冷启动包引导未明确保证直接 CLI 使用本项目源码

- 路径：`drawings/DRW-0001.md:95`、`:109`、`:636`、`:637`、`:3071`。
- 证据：源码位于 `src/codist/`，命令从项目根使用 `{python} -m codist.ledger`。D-08 仅说明初始化文件和“最小包引导”，没有明确安装、模块搜索路径或子进程继承方式。
- 影响：仅创建 `src/codist/__init__.py` 不会自动把 `src/` 放入模块搜索路径。测试中的引导也未必传递给单独运行的 CLI；环境若已有 codist，还可能误用冻结工具或其他安装。
- 建议：在引导交付物中明确源码暴露方案、执行目录及子进程环境，并增加声明层断言：测试与 CLI 的模块来源均解析到本项目 `src/codist/`。本轮只补合同，不要求现在安装或运行。

### D-05：T08 把 suite 的职责复制给单个 CLI，夹具生命周期也不明确

- 路径：`drawings/DRW-0001.md:2849`、`:2861`、`:2873`、`:2885`、`:2897`、`:2909`，对应步骤从 `:3047` 起。
- 证据：完整集成 suite、单个测试方法以及直接 `verify/append/recover/events/query` 命令，都被附上“集成 suite 复跑完整 26 case 并比较异根 hash”的相同断言。单个产品查询命令本身不会复跑 unittest suite。
- 同时，图纸正文声明测试采用临时 Git 根，而直接 CLI 指向固定的 `tests/fixtures/m1/valid`、`write`、`recover`；没有明确哪一步把这些根准备到什么状态、何时清理，以及前一测试结束后是否仍然存在。
- 建议：把完整 26 case 和异根比较限定到 suite 步骤；各直接 CLI 单独声明应看到的输出、业务事件增量及文件差集。明确独立 CLI 夹具的准备者、生命周期和重置规则，避免依赖测试方法偶然留下文件。

### S-01：出图片的 @7 教学不完整，路由后仍需自行拼接关键判据

- 路径：`plugins/codist/skills/codist-drawing/SKILL.md:37`—`:46`、`:77`—`:101`；对照 `codist-flow/SKILL.md:201`—`:242`。
- 证据：出图片说明步骤解析和红灯形式，但没有集中说明当前 @7 的负例码并集、case 点名、生产消费顺序及 `e2e.covers` 的精确出口。完整说明分散在遗留 flow 与码表；路由片 `codist-router/SKILL.md:25` 又把 drawing 阶段导向出图片，并强调一次只加载一片。
- 建议：不必复制字段表；在出图片写作顺序中加入当前 @7 必读小节的准确链接，至少覆盖 `docs/DRAWING-CODES.md:236`、`:492`—`:504` 及产物顺序规则，并明确“同一红灯命令必须转绿”。八问、步骤三件套和生产消费顺序应形成连续的写图指引。

### S-02：评审片没有教授三轴必须由机器事实计算

- 路径：`plugins/codist/skills/codist-review/SKILL.md:19`—`:42`；权威实现为 `tool/src/codist/review_model.py:476`—`:491`、`:527`—`:543`。
- 证据：评审片正确说明了 `review check` 的局限和 AC 全覆盖，却未说明报告的 `type/mode/stage` 来源。实现明确由 `axes(root,type,artifact)` 计算，报告不能自行覆盖；有已注册上一版才是 delta，stage 来自账本。
- 建议：增加三轴的只读获取方式、推导依据及不一致时的处理说明。顺带明确 `input` 包括材料哈希清单，并将“字段形状合法”“覆盖完整”“满足放行依据”分开说明。

## P3

无。

## 13 条 AC 的声明层判断

`strong` 只表示声明有明确、可解析的验证路径，不表示测试已执行。以下判断同时受前述通用红绿链与引导问题限制。

| AC | 判断 | 具体理由；weak 的替代验证 |
|---|---|---|
| AC-01 | weak | 两个原 case 均在 T07；但 W-16 未解释纯 fold 怎样接收并拒绝持久化覆盖请求。替代：明确覆盖请求的实际边，在 `tests.test_contract_event_truth.ContractTests.test_invalid_rejected` 声明中列出该输入、拒绝结果及事件/缓存差集，纯 fold 另验同输入同状态。 |
| AC-02 | strong | T01 保留合法封套/跨段链与缺字段、断号、篡改、未知类型两方向断言，命令和声明创建路径齐全。 |
| AC-106 | strong | T01 明确签名 `confirmed_at` 例外及第二事件时钟拒绝，两条原测试命令完整。 |
| AC-03 | weak | append 能力边明确，但拒绝留痕只指向未具名审计边界。替代：在 `tests.test_contract_event_authority.ContractTests.test_invalid_rejected` 中明确 worker 请求、无业务事件及指定拒绝记录的可复核差集。 |
| AC-04 | strong | T03 明确已提交相对路径、sha256、大小限制和拒绝不提交业务事件，正反命令完整。 |
| AC-05 | strong | T04 明确高水位、发布顺序、空段幂等，以及快照失败/坏链不得发布半成品；对应 case 完整。 |
| AC-107 | strong | T04 单独保留完整越线事件、下一写前轮转，以及不得截断或回滚已成功追加的断言。 |
| AC-06 | strong | T06 区分缺缓存、存在但不一致的 HEAD 和损坏链，并保留无恢复事件/不得伪恢复两方向验证。 |
| AC-108 | weak | 原两个 case 均完整，但 W-13 把其冷缓存负例误作段损坏拒绝。替代：原 `tests.test_contract_recovery_idempotency` 两方法验证重复恢复最多一次、缺缓存零恢复事件；另设缺段方法验证 W-13。 |
| AC-07 | weak | 原 case 完整，但认领任务早于 recover/query/CLI 的创建。替代：最终集成任务整条运行 `tests.test_contract_ledger_read_surface.ContractTests.test_valid` 与 `test_invalid_rejected`，明确逐消费者矩阵、退出 2 和 stderr 首码。 |
| AC-08 | weak | 只读与内存 SQL 目标明确，但写 SQL 输入、拒绝码和零污染观察点仍笼统。替代：在 `tests.test_contract_readonly_queries.ContractTests.test_invalid_rejected` 中列明 UPDATE、DDL、多语句和持久库写入各输入及对应拒绝，比较账本和文件树前后差集；合法 case 明确依赖边与状态连接结果。 |
| AC-09 | strong | T08 整条认领，保留换身份/重签不变及绝对、越级、机器身份拒绝，集成明确比较异根 hash。 |
| AC-101 | strong | T02 明确 OS 锁、崩溃释放、并发唯一写者、锁忙可重试及禁止 pid/stale；两条原 case 完整。 |

合计：**strong 8、weak 5、unverifiable 0**。没有因当前无实现而判为 unverifiable。

## 事实与统计核对

- RUN10 CLI：`run/gates.log:64`—`:68` 共 **5 次、非零 2 次**。另一方法按 `^RUN10 |` 行和非零退出码重新计数，结果一致。历史调用和说明性注释未混入本轮。
- 任务步骤：`5+3+5+5+3+5+5+14=45`；交付物：`8+4+4+4+3+5+5+6=39`。与 JSON 数组求和再次核对一致。
- scope：**10 REQ、13 AC、26 case**。逐 case 比较已注册 PRD：全部只有一个认领任务，各有一条完全相同的命令与期望退出码。未发现删除 case 或替换成较弱命令。
- 首轮 list 原文复算：`64+1+7+1+4=77` 条 block；warning 为 `5+6=11` 条。第二轮 list 保留五条 covers warning；full 拒绝为一条 `E_CONFIRMATION_MISSING`，均与报告相符。
- PRD/ARCH pin 与 `prd/REGISTRY.json:1`、`ledger/current.jsonl:2`—`:4`、计划相符。账本没有本图的注册/验证事件。
- `worker-report.md:2`—`:5`、`receipt.md:3`—`:11` 正确把 done 限定为设计产出，并说明 full 拒绝、未注册、未执行实现/测试。`STATUS: done` 应结合紧随其后的限定读取，不能解释为产品完工。
- `docs/progress.md:355`—`:368` 保留了历史 full 成功或 run5 内容；本轮 `:370` 起的 RUN10 记录与当前状态一致。建议最终追加明确的“本轮最新状态”以免历史文字被误读，保留旧记录。
- `docs/progress.md:594` 的三轴结果，与已读账本及 `review_model` 的规则一致：**drawing / baseline / 里程碑已确认**。
- `review check` 的 `records=ok` 仅支持扫描记录形状合法；当前 placeholder 明说尚未评审，不是语义 pass。

没有发现伪造执行证据、删除原 case、把现有 red 改成 green 求过门或把本轮 full 拒绝隐藏成成功的证据。

## 教学判据补充

错误码允许集合确为全仓既有码表并集，权威在 `tool/src/codist/code_registry.py:48`—`:59`，不是只允许图纸码。码在闭集内不证明目标真实返回它，见同文件 `:63`—`:67`；D-03 正是这两层之间的缺口。

五个入口的 `e2e.target/cmd/covers` 符合 `drawing_selfproof.py:358`—`:372` 的出口声明形状。五条 warning 应保留；它们不能证明测试实际覆盖了产品模块。

评审片已经正确教授 N4、全部 AC 的 `ac_verdicts`、weak/unverifiable 的替代验证，以及 coverage 四面。不能把这些已写明的内容再报为缺失；主要缺口是三轴来源和材料清单的操作指引。

已读 skill 和码表明确标注 M6 增量，本次没有从允许材料中找到标明 M7 的评审教学增量。`worker-report.md:10` 如实报告未读到 M7，不能推断作者已完成 M7 学习。建议 skill 增加当前版本和增量入口说明；没有依据要求读取禁区寻找答案。

大量相同 checklist 回指、通用 `test_contract` 文案和 T08 复制断言属于填表退化信号；其中可定位的缺陷已列出。它们不足以证明作者造假。

缺确认的事实本身不列为缺陷或实现失败。独立干跑早于签署、绑定摘要并处置全部缺口的产品合同见 `prd/PRD-0001.md:61`、`:720`；合法署名及 supervisor 能力来源见 `tool/src/codist/drawing_schema.py:731`—`:751`。当前图纸 `:7` 选择保持未签署，与用户停止注册的边界一致；本次评审不能替代干跑或授权。

## 结论与计数

建议修图后再做独立只读复评；当前未注册，不能声称具备开工条件。

| 范围 | P0 | P1 | P2 | P3 |
|---|---:|---:|---:|---:|
| 图纸设计 | 0 | 2 | 3 | 0 |
| skill 教学 | 0 | 0 | 2 | 0 |
| **合计** | **0** | **2** | **5** | **0** |

存在 skill 教学缺口。没有运行测试，没有给出机器放行结论。
