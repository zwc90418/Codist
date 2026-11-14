P0=0 P1=3 P2=6

[P1] `reviews/` 本身是链接或 junction 时，写入边界可以逃逸。
  src/codist/review.py:239、248、476、700
  证据：允许边界直接取 `(root / "reviews").resolve()`，未检查它是否指向制品目录或根外；`argue` 同样如此。例如 `reviews` 指向 `prd`，报告目标指向另一份 PRD，即可通过检查并覆盖。
  影响：违反 REQ-127、AC-152/c3 的制品只读边界。
  修法：拒绝报告容器及写入路径上的逃逸链接/junction；统一校验真实目标，再执行写入。

[P1] `backoff` 返回的业务结构未定义完整，错误结果会被当成成功。
  src/codist/review.py:32、354、652、664
  证据：合同只规定 `payload: dict`；`due` 缺失或不是列表时直接变成 `[]`，无有效 ID 的条目直接跳过，最终退出 0；有到期任务但没有账本也在第 658 行退出 0。
  影响：T02 无法据此实现可严格消费的返回合同；重试任务可能静默丢失。
  修法：明确并校验 `backoff.payload` 的字段、条目形状及空结果语义；错误结构退出 2 并点名接口，有待落账任务但缺账本时拒绝。

[P1] `argue` 在账本接受事件前覆盖反证文件，落账失败仍留下修改。
  src/codist/review.py:704、712、714、719
  证据：先 `target.write_text(...)`，再 `_append_event(...)`；账本锁冲突或校验失败仅返回错误，没有撤销文件修改。
  影响：违反 R7/R18；命令退出 4 或 2 后，既有反证可能已被覆盖，而账本没有对应事件。
  修法：先完成校验并取得账本锁，采用可恢复的文件发布与落账流程；失败不得覆盖既有反证。

[P2] 通道错误码没有登记校验，不能保证首行是已登记的 `E_<CODE>`。
  src/codist/review.py:349、363、365
  证据：只检查 `code` 是字符串，随后原样打印；`code="BOGUS"` 或含换行的字符串也被接受。
  影响：违反接口合同第 33 行及 W-03/W-04/W-05 的机器错误协议。
  修法：校验失败结果的错误码属于既有登记集合；非法码转换为已登记的接口结构错误并点名接口。

[P2] 能力表约束了角色，但写入种类和事件仍由处理器重复决定。
  src/codist/review_schema.py:105、245
  src/codist/review.py:635、668、715、773
  证据：`request/tick/argue` 硬编码事件，`waive` 丢弃已检查的 `_actor` 后硬编码 supervisor；实际写入没有消费 `Capability.writes`，`ledger_event()` 未被调用。
  影响：REQ-127 的“一张能力表”没有覆盖实际写入决策；修改表中事件或写权限不会同步改变执行行为。
  修法：统一从能力项取得事件、角色与允许写入种类，并在写入前检查。

[P2] `test_c2` 用实现常量驱动验收，不能独立锁住四个合法 type。
  tests/test_m6_review.py:77、79、84
  证据：遍历 `review_schema.TYPES`，再用同一实现的 `check_type` 验证；没有独立断言四项闭集。检查行为只断成功退出和输出中的 type。
  影响：AC-152/c2 在实现删减 type、或跳过实际记录校验时可能仍然通过。
  修法：用合同中的四个字面值驱动 case；增加匹配 type 的坏记录反例，证明实际进入校验。

[P2] CLI 错误边界不统一，存在普通 argparse 输出和裸异常路径。
  src/codist/review.py:821、704、712、399
  证据：直接 `parse_args()`，缺参数时首行是 `usage:`；`argue` 的目录创建和文件写入位于异常处理之外；账本路径中的普通异常又被默认映射成 `E_SEGMENT_TAMPERED`、退出 2。
  影响：破坏统一错误首行及内部故障退出 3 的消费者合同。
  修法：统一处理参数错误和文件异常，区分输入、业务拒绝、系统故障与账本锁；保留锁冲突退出 4。

[P2] 多个子命令接受 `--json`，却不输出独立、可解析的 JSON。
  src/codist/review.py:480、521、673、721、778、796
  证据：`run/tick/request` 在 JSON 前先打印普通文本；`check/argue/waive` 成功时只打印普通文本。
  影响：违反 `docs/M6-REVIEW-REQUIREMENTS.md:712` 的机器输出要求。
  修法：所有命令统一输出结构；JSON 模式 stdout 只输出一个 JSON 值，诊断写 stderr。

[P2] D-04 增加了六个允许目录之外的文件。
  tests/fixtures/review/README.md:1
  证据：Git 状态显示新增顶层 `tests/fixtures/review/README.md`，不属于本轮限定的六个新增目录。
  影响：超出本轮 D-04 的明确范围。
  修法：将说明合并到允许目录内的 README，移除这份新增顶层文件。

六项核对结果：

1. **四个 case**：c1 在 `tests/test_m6_review.py:56` 同时断退出码、错误码及“不支持”；c3 在第 114、123 行断能力拒绝，并比较文件快照；c4 在第 188、197、199 行扫描 skill 并调用 doctor，后者在 `src/codist/doctor.py:680、690` 使用真实 parser。未发现 `skipTest` 或空断言；c2 存在上述缺口。
2. **能力权威**：type 闭集在 `review_schema.py:27`；角色经第 98 行复用账本表，CLI 在 `review.py:258` 检查。当前角色限制有效，但事件及写入种类没有统一消费能力表。
3. **消费形状**：`review.py:114、123、124、142` 满足 run/tick 参数与 root 缺省 `"."`；制品在第 172 行按 cwd 读取，摘要不接收 root。配置接口收到 root，账本及报告也使用 root。
4. **惰性接口**：`review.py:287、307、331` 对导入缺失、函数缺失、调用签名错误和顶层返回类型错误进行了处理；错误码登记与 payload 深层合同仍有上述缺口。
5. **写入边界与 payload**：`check/status` 路径只读。request、argue 的 payload 对应 `ledger_shapes.py:171、202`；waive 使用 `ledger_core.py:406` 的构造器，并在 `review.py:754` 要求 operator 授权来源。写路径及失败副作用存在上述问题。
6. **能力基线**：已比较 HEAD 并重算摘要：原 366 项内容及顺序不变，仅追加 24 项，均为指定认领字段；模块＋7 子命令＋16 旗标与 parser 声明逐项对应。`ratchet.total=390`，两个计数断言在 `tests/test_capability_claim_binding.py:52、53` 同步；摘要与 `tests/test_code_capability_trace.py:44` 完全一致。

补充核对：未见 `p2-debt/` 或真实 `prd/ arch/ drawings/ ledger/ reviews/ skills/` 的工作区改动；custom 目录只有说明文件，没有合法占位。新模块依赖 `ledger_core/ledger_store`，未引入被禁止的 `codist.ledger`。本次未修改文件、未运行测试套件或 closure；历史上是否执行过真实根 closure，静态审查无法证明。D-05 尚未落盘，按本轮约定暂不计缺陷。