**结论：不通过。P0: 0 / P1: 4 / P2: 6 / P3: 0。**

正常路径已经能从通道取答，不再要求只读评审者写文件。阻断验收的是：**合法的 stdout 最终收据可能被拒，旧消息或错绑请求的答案反而可能被采信**；此外，解析器的 CPU 和内存开销仍没有可靠上限。本次只读，未修改文件、未运行测试套件或复现命令。

**逐条 Finding**

| 级别 | 文件:行号 | 问题、影响与修复建议 |
|---|---|---|
| P1 | `src/codist/channel_adapter.py:320` | **会用历史消息替代最终答复。** Codex 把所有消息倒序交给解析器，`type=="message"` 甚至不核对角色；agy 在终端响应之后还会尝试历史 assistant/step。最终回复撤回结论或没有三栏时，先前草稿仍可能成为正式报告。Codex 只取最后一条明确属于 assistant 的最终消息，agy 只取已验证终端事件的响应；解析失败走回退，不翻历史。 |
| P1 | `src/codist/review_channel.py:1070` | **`request_hash` 拒绝可被第二个解析器绕过。** adapter 遇到不匹配的 receipt 会返回原文；业务解析器看到相同外壳，又在不知道预期 hash 的情况下递归解析 `result`。因此，即使当前请求有合法执行收据，另一条 stdout 消息中绑定别的请求的三栏也可能被接受。只在 adapter 一处验签、拆封；错绑收据应作为失败候选，不能再当普通文本扫描。 |
| P1 | `src/codist/review_channel.py:1043` | **围栏扫描没有可靠 CPU 上限。** 正则中的空白匹配和任意文本匹配可在未闭合围栏上反复回溯，而且它在限制 `{` 候选数之前运行。子进程即使已正常退出，父进程仍可能卡在解析阶段，无法回退。改用单趟围栏扫描，并限制候选数和累计解码字节。 |
| P1 | `src/codist/channel_adapter.py:312` | **每条记录有限，整个 stdout 没有限。** 即使 `output.json` 已有可用答案，仍先扫描全部 stdout，把所有消息正文存入列表；agy 同样累积，调用者还保留去重集合和诊断。长日志可耗尽评审进程内存。应按来源优先级惰性取答，流式只保留必要的最终消息，并给总读取量和诊断量设上限。 |
| P2 | `src/codist/review_channel.py:1178` | **真实 Codex 的 stdout-only 成功路径不可达。** 原生 adapter 只从输出文件验证 receipt（`src/codist/channel_adapter.py:158`）；文件缺失时，即使 stdout 最后一条是绑定当前请求的合法收据，也会先返回 `receipt_unverifiable`，随后直接跳过取答。新增 stdout 测试仍创建了有效的 `output.json`。应让原生 adapter 对 stdout 最终收据执行同等验证，用真实 adapter 加假 runner 覆盖“无输出文件”场景，而不是放宽收据要求。 |
| P2 | `src/codist/review_channel.py:1168` | **回退组的探针凭据是用待验证组自身构造的。** 只读开关仍会被检查，但组身份是在与自己比较；成功后又改写 `probe.actual_group`，原 `attempts` 仍只证明首选组探针成功。在 legacy 探针配置与 agents 的第二组不一致时尤其有影响。应保留原探针事实，用真实配置核对回退组，分别记录探针选组与最终执行组；不能仅靠改两个字段让 `review check` 通过。 |
| P2 | `src/codist/channel_adapter.py:320` | **异常 Unicode 会中断整轮，而非回退。** JSON 消息可解出含孤立代理码位的字符串；此处及 agy 对应分支直接 `.encode("utf-8")`，异常会逸出通道循环。`_run_report` 随后把它归到 `/artifact`，既误报对象，也不尝试二号。应在候选来源边界捕获编码错误，记录来源、字节数及安全预览，然后继续。 |
| P2 | `src/codist/review_channel.py:1192` | **回退元数据被重复计入 64 KiB 报告。** 同一失败列表进入 `probe` 和 `proof`，而 `proof` 又同时进入 `reviewer.channel` 与 `rubric.lenses.channel`。原因只按字符截断，provider/model 没有对应字节预算；原本可发布的临界大小报告会因回退而被拒。详细失败链只存一处，其余位置引用，并按序列化字节数控制诊断预算，不裁剪 findings。 |
| P2 | `src/codist/review_channel.py:1205` | **legacy fixture 的单次调用兼容分支会漏掉真实备用组。** 首选为 `fixture`/`fake` 且答案解析失败就直接 `break`，即使后续有合法只读通道，也会报告“全部失败”。保留纯 fixture 的 `calls=1` 契约，但把例外限定在明确的纯夹具模式，并覆盖 fixture 与真实通道混配。 |
| P2 | `src/codist/channel_adapter.py:286` | **符号链接检查与实际打开分离。** 静态叶子链接会被跳过，但父目录链接、Windows 重解析点或检查后替换不由 `is_symlink()` 保证；stdout 与兼容答案文件也采用类似读法。应以受信临时目录为根，验证路径链及实际打开的文件身份，只从该句柄做有界读取。 |

**四条业务判据**

1. **只读取答：部分通过。** `read_only=True` 保留；提示不再要求写盘，首行仍含 `lens-answer.json`，且保留“不得运行测试命令”。通道输出优先于兼容文件。未通过的是最终消息选择，以及没有输出文件时的原生 Codex 路径。
2. **三栏解析与诊断：部分通过。** 普通缺栏或非 JSON 文本能报告通道、来源、字节数、原因及预览。但超长 stdout 记录会被 `_records` 丢弃，可能最终误报“无通道输出 … 0B”；异常 Unicode 则可能被报成 `/artifact` 错误。全路失败统一使用 `E_FIELD_MISSING`，不能仅凭错误码区分执行失败、收据失败和缺栏。
3. **回退与验真：部分通过。** 正常的非零退出、超时、`receipt_unverifiable` 及普通缺栏都进入回退；无只读凭据的备用组不会执行。成功时有 stderr 日志和报告字段，无回退时不额外添加 `fallback`。新增端到端测试覆盖了 `check` 所比较的索引、provider、model，但不能证明回退组实际经过所声明的探针，亦未覆盖上述异常路径。
4. **C-01：有成功旁证，未独立验全。** `dispatch/M9/REVIEW-LENSES/run/C-01.log:1` 记录了生成 `CHANNEL-PROBE.json` 和 `review check … records=ok`；该 `run` 成功输出之后的代码直接返回 0。正式报告存在，大小 **9,373 字节**。当前只读身份读取报告及其候选副本均被拒绝，因此不能声称已亲眼核实三个栏位或 findings 数量。

**其余边界与架构核对**
- **数值与大小：** 最终选中的三栏对象会经 `allow_nan=False` 校验，普通 `NaN`/`Infinity` 不会作为有效答案发布。文件候选使用 `MAX_ANSWER_BYTES + 1` 有界读取；这不是整份 stdout 的资源上限。大量 `{` 的解码尝试虽限为 64 个，仍先物化全部位置，也未解决围栏回溯。
- **既有契约与棘轮：** 未见既有断言被放宽。`channel_adapter.py` 为 361/400 行，`review_channel.py` 为 1374/1415 行。与新取答逻辑无关的紧凑化差异中，未发现独立行为回归；移除的局部 `ctypes` 导入已有模块级导入承接。
- **硬约束与架构：** 源码差异未写死 provider/model/effort，也未新增把三栏写入账本或图纸的路径。工作区另有 `dispatch/`、`ledger/` 改动，不能仅凭本次差异归责。M1 已有新增测试，但真实 adapter 与解析器之间的接缝覆盖不足；R2 的延迟反向依赖原已存在，本次继续使用；R3 的收据拆封重复、R6 的错误归类、R21 的资源预算是本轮实质缺口。R22 的组排序有显式顺序，但确定地选中旧草稿，仍不等于选中了正确答案。