**暂不能收口：P0=0 P1=3 P2=1。** 本轮只读审查并核对证据哈希，未运行测试套件、未修改文件。

r2 六项逐条复核：

| r2 项 | 复核结果 |
|---|---|
| ARCH 坏条目静默过滤 | `revision` 类型负例已修；注册表值域校验仍有遗漏，见① |
| 无 `task.*` 屏蔽收口 | 已修，新增断言覆盖；本项 0 |
| 必需 pin 集合不完整 | 已补三类来源；源 pin 损坏仍被跳过，见② |
| 内容哈希与字节哈希混用 | PRD、ARCH 已分开核验；drawing 分支仍有缺口，见③ |
| 里程碑三套版本 | 已统一采用 `object.rev`；本项 0 |
| 排序键不完整 | canonical 兜底及 exits 类型区分已实现；本项 0 |

**P0：0。**

**P1：3 项。**

① **非法注册版本仍可充当“上一版”。**  
位置：[review_store.py:155](/F:/codist/src/codist/review_store.py:155)、[review_store.py:164](/F:/codist/src/codist/review_store.py:164)。PRD/drawing 分支依赖的 loader 仅检查 `isinstance(revision, int)` 和哈希是否为字符串，因此 `revision=true`、`0`、负数及非法哈希仍能进入版本集合。例如只有 `revision=0` 的记录，工作稿仍会得到 `previous_revisions=[0]`、`mode=delta`。ARCH 的 `arch_id` 也仅检查非空字符串。  
**判据：**REQ-128，坏注册事实必须 fail-closed，无合法上一版不得 delta。  
**修法：**三个注册读取面统一校验 ID 格式、正整数且非 bool 的版本、64 位哈希；非法条目抛错，补对应负例。

② **源 pin 缺失或损坏被静默当作“无上游”。**  
位置：[review_store.py:435](/F:/codist/src/codist/review_store.py:435)、[review_store.py:454](/F:/codist/src/codist/review_store.py:454)、[review_store.py:477](/F:/codist/src/codist/review_store.py:477)。`_content_pin` 遇到缺字段、错误类型等返回 `None`，调用方直接过滤，并未按注释“判缺失”。同时 `read_registered` 只核登记身份，再读取当前文件。按此路径，已登记图纸快照损坏为 `[]`，报告绑定其当前字节并声明空 pins，仍可能通过输入检查。  
**判据：**REQ-129，完整 pin 集合必须来自可验证的已注册内容，无法取得不等于空集合。  
**修法：**严格验证源产物及必需 pin；缺失、坏形状直接拒绝。旧 schema 的可选 ARCH pin须显式区分，并核对快照与注册事实。

③ **drawing pin 没有验证实际内容是否改变。**  
位置：[review_store.py:376](/F:/codist/src/codist/review_store.py:376)。`_registered_drawing_hash` 仅比较 JSON 自带的 `drawing_hash` 与注册表字符串；修改快照中的 tasks、architecture 而保留该字段，仍返回旧哈希，使用该 drawing pin 的报告不会因此 stale。  
**判据：**REQ-129，内容哈希不能由待验证文件里的同名字段自证。  
**修法：**核对对应 `drawing.validated.payload.json_hash` 与实际文件 SHA-256，再核内容哈希和身份；可复用既有 `drawing_registry._artifact_matches` 判据。补“改内容、保留 drawing_hash、报告不变”的拒绝断言。

**P2：1 项。**

④ **最终全量测试证据 `90g` 缺失。**  
位置：[gates.log:30](/F:/codist/dispatch/DRW-0016/T08-T09/run/gates.log:30)。注释声明以 `90g…98g` 为准，但实际只有 `91g…98g`；没有 `90g` 输出文件或日志行。因此无法核对其退出码、SHA-256、`Ran NNNN / OK`，也无法与最终报告数字比对。  
**判据：**M1及本轮明确要求的最终证据集合。  
**修法：**由 worker 在最终修改后捕获全量测试，通过证据工具追加 `90g`，并在评审完成后的报告中引用实际数字；不能沿用修复前的 `90f`。

五个必答面的结论：

1. **三轴：部分通过。** 判据不采纳报告声明；无上一版 delta、六档及无 task 已收口路径已有实现。注册表 fail-closed 尚受①影响。
2. **`@2` 契约：0。** 三个上限集中定义，超限拒绝、不裁剪；排序及反序字节比较已有断言。`@1` 可解析，验证与放行入口均拒绝。
3. **输入绑定：未通过。** stale 为 block；逻辑名材料、错 rubric、孤立快照、缺 scope及 coverage 缺项均有拒绝路径。剩余问题见②③。
4. **两条探针：0。** 均先真实调用再无条件 fail；失败消息逐字一致。
5. **既有测试：0。** `ReviewEntry` 方法未改，未删测试、放宽断言或新增 skip；T02 `_report_channel` 仍解析第一段 JSON 围栏。

额外检查：新增拒绝码 **0**、新增子命令 **0**、所审判定路径新增墙钟调用 **0**；`at=unspecified` 不可放行，`run` 写报告前仍调用 `validate_report`。新增用例有返回值、拒绝码及不截断断言，临时夹具有清理机制。

已核对现存 **16 条 g 系列**输出，SHA-256 全部匹配；两条探针记录退出 **1**，其余退出 **0**，`98g` 为 **28 tests / OK**。缺失的 `90g` 不计为通过。

**P0=0 P1=3 P2=1**