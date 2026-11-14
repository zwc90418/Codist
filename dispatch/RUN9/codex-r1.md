复核结论：未发现 P0/P1 级忠实性问题；发现 **7 项 P2：作者可修 3 项，工具/skill 缺陷 4 项**。需要定向复审。本文仅是只读忠实性复核，不是产品终审，也不是正式 `codist/review@2` 放行报告。

本轮未运行测试套件、图纸证据命令或 codist CLI，未修改文件。命令结果依据获准读取的原始日志、源码合同和注册产物交叉核对。

**忠实性与命令记录**

最终图纸符合 M1 的 10 REQ、13 AC 范围，PRD/ARCH pin 与上游一致。核对结果：

- 8 任务、61 步骤、17 交付物；每条 AC 恰由一个任务完整认领。
- 26 个原 case 的命令和期望退出码逐条保留，均进入所属任务的完成证据。
- 8 个 red 步骤均为预期退出 1，并各有同命令退出 0 的 green 步骤；排除了缺文件、ImportError、语法错误和零测试冒充 red。
- MD 与注册快照的任务内容一致，架构内容按 ID 排序后也一致。
- 回执所列 MD、快照字节 SHA256 均与实际文件吻合。

未见把未来测试写成已经运行、统一替换负例码、用 scaffold 代替业务验收的情况。`compileall` 改为未来交付的 scaffold unittest，保留了编译、导入、非零收集的检查目的，属于合理修法。

但获准材料没有完整初稿，因此“整个修改历史绝无删步骤或改断言”不能逐字追溯；能够独立确认的是最终原 case 完整、当前红绿合同成立，以及日志显示的修复位置。此限制不构成作者造假的证据。

只统计 [gates.log](/E:/codist_run9/run/gates.log:64) 中以 `RUN9 |` 开头的记录：

| 次序 | CLI 参数 | 退出码 |
|---|---|---:|
| 1 | `next` | 0 |
| 2 | `drawing check … --stage list` | 2 |
| 3 | `drawing check … --stage list` | 0 |
| 4 | `drawing check … --stage list` | 0 |
| 5 | `drawing check …` | 0 |
| 6 | `review check --type drawing --root .` | 0 |

合计 **6 次调用、1 次非零**；两条 `RUN9_DIAGNOSTIC` 不计入。首轮原始输出确有 95 个 block：64 checklist、17 step-intent、8 command-unresolved、5 forbidden、1 trace；另有 5 个 warning。后续检查各有 covers×3、终端消费豁免×2。

[worker-report](/F:/codist/dispatch/RUN9/worker-report.md:8) 和 [receipt](/F:/codist/dispatch/RUN9/receipt.md:29) 明确说明未生成语义 pass、完整 M6 门未验证、r1 待返回。因此 `STATUS: done` 表示本轮出图工作完成，不能据此判为虚报评审完成。

**具体 findings**

1. **P2／作者可修：AC-07 的“各消费者”验证缺少明确的最终接线证据。**  
   位置：[图纸 W-15](/E:/codist_run9/drawings/DRW-0001.md:482)，以及 `/tasks/1/steps/3`、`/tasks/1/steps/4`。W-15 要证明 `plan#main → ledger_store#events`，却引用 T02 的读面合同测试；T02 执行时，T08 的 `plan` CLI 尚未交付。T08 后续明确增加了 verify 缺段负例，却没有同等明确声明 plan 缺段负例。现有声明仍允许只证明底层 reader 拒绝，未证明 plan 消费该拒绝。  
   **最小修法：**在 T08 明确补入真实 plan subprocess 的多段成功、缺段/seq 空洞拒绝场景，断言退出 2、stderr 首码及无副作用，并将 W-15 绑定到该集成证据；说明最终消费者覆盖的收集时点。保留原 AC-07 两个 case。

2. **P2／作者可修：JSON/SQL 的 CLI 接口仍停留在“待接入选项”。**  
   位置：[图纸正文](/E:/codist_run9/drawings/DRW-0001.md:11)，`/architecture/entrypoints/2`、`/architecture/wiring/13`、`/tasks/7/steps/8`。纯函数 `query_readonly(rows,dependencies,sql)` 已有合同，但唯一具体 plan invoke 是 `--stdout`；JSON/SQL 的实际 argv、输出判据和拒绝路径没有展开。`test_queries` 的通用描述不能消除接口歧义。  
   **最小修法：**声明具体参数及输入输出合同，并在现有 `test_queries` 中列明文本、JSON、SQL 连接依赖与状态、UPDATE/多语句拒绝的 argv/断言矩阵。这里只需完善设计，不要求 N4 现场执行。

3. **P2／作者可修：日志摘要出现不存在的错误码。**  
   位置：[gates.log:273](/E:/codist_run9/run/gates.log:273)、[297](/E:/codist_run9/run/gates.log:297)。摘要写 `codes=E_COVERS_DECLARED`，原始输出实际为 `W_E2E_COVERS_DECLARED`。这会让只读摘要的统计者误认成功调用产生了 E 类错误。  
   **最小修法：**追加更正注释，说明两处均为 warning 摘要提取错误；保留历史原始记录，不改调用数和退出码。

4. **P2／工具缺陷：raw 工作稿路径被定位成下一版，未核其机器块 revision。**  
   位置：[review_model.py:186](/E:/codist_run9/tool/src/codist/review_model.py:186)、[190](/E:/codist_run9/tool/src/codist/review_model.py:190)，日志 [312](/E:/codist_run9/run/gates.log:312)。源码将无 `.revN` 的路径按“最新注册版本＋1”定位，所以同一 rev1 工作稿得到 rev2/delta；显式 rev1 快照得到 rev1/baseline。回执准确报告了此差异，不能指控作者虚构 rev2。  
   影响是评审目标版本及 baseline/delta 选择可能与被读内容错位；[review.py:937](/E:/codist_run9/tool/src/codist/review.py:937) 还会把推导版本写入报告 input。  
   **维护者最小修法：**核对原图声明的 ID/revision 与注册内容后定位目标，或提供明确的目标版本参数并拒绝冲突。显式快照可用于 axes 定位，但四问仍须读取原图合同；快照的 `drawing-json@1` 不能冒充原图 `drawing@7`。本轮不修改工具。

5. **P2／skill 缺陷：M6 教学遗漏四问题面、专属字段和 N4 边界。**  
   位置：[review skill:30](/E:/codist_run9/plugins/codist/skills/codist-review/SKILL.md:30)。它已讲 input、coverage、全部 AC 判级及 alternative，但未教：
   - `drawing-four#1..#4` 的具体题面；
   - `questions` 按题 ID 建对象，`verdict=clear|finding`；
   - 第 2 问必须有 `wiring`，第 4 问必须有 `tasks` 和预算判断；
   - N4 只判声明完整性、可解析性，不要求实现或执行证明。  
   
   实际权威在 [review_rubric.py:424](/E:/codist_run9/tool/src/codist/review_rubric.py:424)、[1610](/E:/codist_run9/tool/src/codist/review_rubric.py:1610)、[1571](/E:/codist_run9/tool/src/codist/review_rubric.py:1571)，仅指向 `review_schema.REPORT_FIELDS` 找不到这些语义。  
   **维护者最小修法：**增加四问最小骨架、上述字段和 N4 正反例，并准确指向 rubric 源码。本轮不修改 skill。

6. **P2／skill 缺陷：@7 冷启动教学遗漏八问形状与步骤命令解析范围。**  
   位置：[drawing skill:37](/E:/codist_run9/plugins/codist/skills/codist-drawing/SKILL.md:37)、[flow skill:129](/E:/codist_run9/plugins/codist/skills/codist-flow/SKILL.md:129)。flow 已教 red/green、case 点名、消费顺序和 created 覆盖，不能笼统说 @7 没有教学；具体遗漏是固定顺序的 `checklist[{q,ref}]`，以及步骤命令须落在入口、声明模块或允许的运行器范围。  
   首轮 64 个 checklist 错误和 8 个 compileall 拒绝显示这些遗漏确实影响冷启动。compileall 被拒本身符合工具合同，不是工具误判。  
   **维护者最小修法：**补八问 q/ref 示例和合法 scaffold unittest 示例，解释可移植命令仍须通过解析范围检查。本轮不修改 skill。

7. **P2／skill 缺陷：`records=ok` 的教学边界过宽，并错写 RUN9 行为。**  
   位置：[review skill:21](/E:/codist_run9/plugins/codist/skills/codist-review/SKILL.md:21)，实现为 [review.py:1032](/E:/codist_run9/tool/src/codist/review.py:1032)。真实边界是扫描已有文件：placeholder 调专门校验；匹配类型的 `.review.json` 仅做部分 artifact 检查。没有要求必须存在一条记录，空集合也可能返回 ok；更不核完整 @2、字节绑定、coverage、四问或放行结论。  
   skill 所写“RUN9 agent 把它当成评审过了”也与本轮草稿明确限定语相反。  
   **维护者最小修法：**准确写出扫描边界和空集合行为，删除或更正错误的 RUN9 归因。不能将这项 skill 错误算成作者虚报。

**四问判断**

- **遵循 ARCH：**8 个模块的路径、层归属均落在注册 ARCH 内；CLI 装配 IO 并注入 domain 的方向有明确声明。未发现声明层面的架构违背。
- **需求能否解决、接线怎么验：**核心读写、授权、轮转、恢复、fold 合同可解析；真实 CLI invoke 和 subprocess e2e 均有声明。AC-07、AC-08 的不足见 finding 1、2。
- **AC 验证可靠性：**逐条判级如下；“strong”仅表示 N4 设计声明足够，不表示功能已通过。
- **任务顺序和预算：**唯一入口 T01，两支 DAG 收敛于 T08；共享文件增补串行，顺序合理。T03 合并授权、外部证据、OS 锁，T08 有 16 步，预算尚无量化依据，应在正式四问中重点估算；不能凭此断言已经超预算，也不要求本轮提供派工收据。

下表证据均指图纸的同名 run、交付物和 expected，并对照 pin PRD 的完整 criterion。替代命令仅作为未来合同，**本轮未执行**。

| AC | 判级 | 声明证据与判断／替代验证 |
|---|---|---|
| AC-01 | strong | T06，C-06-04/05；事件重放、删缓存等价、拒绝持久回写及无副作用均有绑定。 |
| AC-02 | strong | T01，C-01-04/05；封套、跨段链及缺字段/断号/hash/未知类型反例保留。 |
| AC-03 | strong | T03，C-03-04/05；append 前能力判定、validator/worker 边界及拒绝留痕有合同。 |
| AC-04 | strong | T03，C-03-06/07；已提交相对路径、sha256、4KiB 上限和失败不发布均有声明。 |
| AC-05 | strong | T04，C-04-04/05；高水位、空段幂等、快照失败/坏链无半轮转产物有合同。 |
| AC-06 | strong | T05，C-05-04/05；缺缓存、已有不一致 HEAD、坏链三种情形已区分。 |
| AC-07 | **weak** | T02 的 C-02-04/05 与 W-15 未充分落实最终消费者路径。替代：补强 T08 后运行 `{python} -m unittest tests.test_m1_cli.CliTests.test_queries`，明确断言 plan 多段读取及缺段/空洞退出 2、stderr 首码和无副作用；静态复核对应 T08 expected、W-15 绑定。 |
| AC-08 | **weak** | T07 的 C-07-04/05 覆盖纯查询合同，T08 CLI 的 JSON/SQL argv 尚不具体。替代：补齐 argv/输出矩阵后，以 `{python} -m unittest tests.test_m1_cli.CliTests.test_queries` 验证 JSON、SQL 依赖连接、非法写入/多语句拒绝及无文件事件差集；静态复核 EP-03、W-14 和 T08。 |
| AC-09 | strong | T01，C-01-06/07；换机器身份/重签 hash 不变，绝对及越级路径污染拒绝有绑定。 |
| AC-101 | strong | T03，C-03-08/09；OS 锁、崩溃释放、忙可重试、禁止 pid/stale 和锁内子进程已声明。 |
| AC-106 | strong | T01，C-01-08/09；confirmed_at 签名例外及第二事件时钟拒绝的原 criterion 保留。 |
| AC-107 | strong | T04，C-04-06/07；写后越线完整保留、下一写前轮转及禁止截断/回滚已声明。 |
| AC-108 | strong | T08，C-05-06/07；整条认领，恢复业务幂等明确为 type+last_hash，冷启动不得写恢复事件。 |

判级合计：**strong 11、weak 2、unverifiable 0**。

最终计数：**P0=0、P1=0、P2=7、P3=0**。其中作者可修 3 项，工具/skill 缺陷 4 项；后者仅提交维护者记录。需要对作者三项进行定向复审；图纸内容修订应真实升版、重签并由工具注册，不能原地修改已注册 rev1。本文不提供产品终审 pass 或开工许可。