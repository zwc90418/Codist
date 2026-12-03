verdict: fail

**T03 不能按“跨派发 delta 前报已绑定、无绕过”验收。** C-06 的第二次派发生成了没有前报的 baseline 报告，测试随后把正确摘要补进 `submission`，`accept_code` 就返回了 `accepted`。反过来，真实督导没有补这个字段，同一任务只要已有前次报告，正常受理就会被拒。[C-06 正例](/F:/codist/tests/test_m10_cross_dispatch.py:141) · [受理核验](/F:/codist/src/codist/cross_dispatch_prior.py:382) · [督导调用](/F:/codist/src/codist/supervisor_wake.py:317)

### P1

1. **提交方可以在评审结束后补填前报，无法证明本轮用它做过 delta。** 核验器从 `submission` 取 `prior_review` 或 `cross_dispatch_prior`，从实际报告只取派发 ID 和轮次。C-06 本身就是反例：D2 没有使用 D1/r2，事后补摘要仍获受理。只填最近报告的路径也可通过。最小修法是让受理侧从本轮已验证、已持久化的运行证据取前报绑定，对照工具裁定的五字段摘要；把现有 C-06 改作拒绝用例。图纸已将 CLI 接线顺延，若当前证据格式尚不能表达跨派发绑定，应明确留下该接缝。 [取提交自报字段](/F:/codist/src/codist/cross_dispatch_prior.py:353) · [读取实际报告](/F:/codist/src/codist/cross_dispatch_prior.py:369) · [现有报告前报契约](/F:/codist/src/codist/review_lenses.py:223) · [图纸分工](/F:/codist/drawings/DRW-0058.md:26)

2. **公开选择和核验入口允许调用方删掉中间派发。** `_load_events` 收到 `events=` 后只检查元素是映射。若磁盘有 D1、D2 两份正式报告，D3 准备派发时传入删去 D2 生命周期的事件序列，再显式指定 D1，工具就会认 D1 为最近报告。直接调用公开核验入口也有同一问题。`accept_code` 自己读取已验证账本，所以这个参数绕过发生在公开薄入口。最小修法是让公开入口自行读取已验证历史，将复用 `accept_code` 内部快照的接口收为私有，并补“磁盘有 D2、调用方漏 D2”的反例。 [事件入口](/F:/codist/src/codist/cross_dispatch_prior.py:90) · [派发薄入口](/F:/codist/src/codist/dispatch.py:754) · [受理读取账本](/F:/codist/src/codist/submit.py:707)

3. **把半截派发指定为当前派发，就能选中它的报告。** 现有测试已经造出只有 `requested`、磁盘上却有正式报告的 `D-half`，但查询时传的是 `D-real-01`。改为 `dispatch_id="D-half"`，第 128 行会把它纳入 `verified`，第 328 行又允许选择当前派发的报告，于是返回 `half_path`。最小修法是分别记录“当前派发的序号”和“有资格贡献前报的派发”，不要让前者自动取得后者资格；用原夹具补这一断言。 [资格判断](/F:/codist/src/codist/cross_dispatch_prior.py:127) · [候选范围](/F:/codist/src/codist/cross_dispatch_prior.py:324) · [现成反例夹具](/F:/codist/tests/test_m10_cross_dispatch.py:343)

4. **跨派发核验已经改变旧任务和真实督导的受理条件。** `accept_code` 对所有代码任务无条件调用新核验。唤醒督导和独立裁决入口构造的提交都没有前报字段；同任务 D1 有报告后，D2 即使通过收据与独立评审检查，也会在缺少前报字段处报 `E_REVIEW_RECORD_STALE`。这条规则同样会作用于 M10A／首图任务的再次受理。最小修法是按已注册的适用契约启用新规则，从可信证据取绑定，并用真实督导提交形状分别覆盖旧任务和启用 REQ-202 的任务。 [无条件调用](/F:/codist/src/codist/submit.py:721) · [缺字段拒绝](/F:/codist/src/codist/cross_dispatch_prior.py:385) · [唤醒督导构造提交](/F:/codist/src/codist/supervisor_wake.py:282) · [裁决入口](/F:/codist/src/codist/supervisor.py:227) · [REQ-202 范围](/F:/codist/prd/PRD-0001.md:2478)

### P2

1. **正式报告换一个合法文件名，就会被误判为损坏。** 发布端接受 `reviews/RV-d2.review.json`。扫描器按文件名后缀直接跳过它，随后又因 `candidate.json` 指向一个存在却不在 `markers` 中的文件而报 stale，后续派发无法选择这份报告。最小修法是按文档 schema、类型及候选收据识别正式报告，并为该名称补发布到选择的接缝用例。 [发布端后缀规则](/F:/codist/src/codist/review.py:798) · [扫描过滤](/F:/codist/src/codist/cross_dispatch_prior.py:140) · [候选复核](/F:/codist/src/codist/cross_dispatch_prior.py:187)

2. **报告只读成立，摘要到受理落账之间仍有竞态。** 输入不变时，排序和摘要稳定；第 232 行也能发现两次读取之间的报告变化。但核验返回后，`accept_code` 丢弃了前报摘要。若此时前报被替换，或又发布一个应承接的轮次，督导落账前复核的 `digests` 只含本轮信封、收据和本轮报告。最小修法是把核验所得绑定传到受理提交边界，在那里复核前报摘要及最近轮次；发生变化就拒绝或重试。 [读回与摘要](/F:/codist/src/codist/cross_dispatch_prior.py:232) · [核验返回值](/F:/codist/src/codist/submit.py:721) · [落账复核清单](/F:/codist/src/codist/supervisor_wake.py:299) · [落账前复核](/F:/codist/src/codist/supervisor_wake.py:366)

3. **派发侧的精确错误码只存在于文案里。** `DispatchError` 对外只有 `kind` 和 `detail`，C-07 用 `assertIn` 搜索文案中的 `E_FIELD_OUT_OF_RANGE`。机器调用方无法按结构化字段区分契约规定的拒绝码。最小修法是保留现有 `kind`，同时透传 `code`，让 C-07/C-08 直接断言 `exception.code`。 [异常类型](/F:/codist/src/codist/worker_runtime.py:23) · [薄入口映射](/F:/codist/src/codist/dispatch.py:756) · [C-07 断言](/F:/codist/tests/test_m10_cross_dispatch.py:177)

4. **畸形绑定可逃出受理异常契约。** 五个键齐全但 `prior.path=null` 时，归一化得到 `None`，随后触发 `AssertionError`，薄入口只捕获 `PriorError`。最小修法是在摘要校验中显式拒绝空路径，返回 `E_FIELD_OUT_OF_RANGE`，并覆盖公开受理入口。 [空路径断言](/F:/codist/src/codist/cross_dispatch_prior.py:80) · [异常转换](/F:/codist/src/codist/submit.py:698)

### AC-228 逐条对照

| 判据 | R1 判定 | 静态核对 |
|---|---|---|
| c1 最近正式报告作 delta 前报 | **未通过** | 真实完整账本、普通正式文件名下按派发序和轮次取最近，摘要来自读到的字节。同轮冲突有拒绝；普通复制件不会取代原件，单独改名会因自声明路径不符被拒，软链不能作为正式报告读取。事后补摘要、可注入历史及 `D-half` 反例仍成立。[扫描与校验](/F:/codist/src/codist/cross_dispatch_prior.py:207) · [链接检查](/F:/codist/src/codist/review_report.py:32) |
| c2 显式更早报告拒绝 | **完整账本路径成立，公开入口可绕过** | 分隔符归一化后按规范路径精确比较。绝对路径、`..`、`./`、大小写变化都不能把旧报告变成最新报告；签批别名也须指向最新原件。此路径在报告写入前拒绝。P1-2 可通过删减历史使旧报告被认作最新。[路径归一化](/F:/codist/src/codist/cross_dispatch_prior.py:68) · [显式比较](/F:/codist/src/codist/cross_dispatch_prior.py:265) |
| c3 跳过中间轮次拒绝 | **两种常规反例成立，完整性未通过** | 同派发 `r1→r3`、完整历史下跨过已有 D2 报告的旧摘要均报 stale。中间派发确实没有落盘报告时继续承接 D1，符合“最近已落盘”的口径；只有报告而无已验证派发时通常忽略。删减历史与指定半截派发为当前派发仍能改变结论。[轮次连续性](/F:/codist/src/codist/cross_dispatch_prior.py:253) · [跨派发摘要比较](/F:/codist/src/codist/cross_dispatch_prior.py:278) · [无报告用例](/F:/codist/tests/test_m10_cross_dispatch.py:395) |

**受理与写集。** `accept_code` 只有一个返回 `accepted` 的出口，经过新核验；早返回只产生 `completed`，dry-run 做计划，已提交裁决的幂等重放返回既有事件。未发现异常分支把核验失败转为新受理。对照 HEAD，`request()`、派发事件形状、code 三栏和 `exits[]` 均未见 T03 改动。四文件实测分别为 388、796、725、407 行。共享工作区存在其他未提交改动，仅凭当前快照无法独立归属其作者。本次未写文件、未运行测试；8/8、53/53、10/10 和 `arch check` 结果均按交付收据引用。[受理出口](/F:/codist/src/codist/submit.py:703) · [dry-run](/F:/codist/src/codist/supervisor.py:199) · [幂等重放](/F:/codist/src/codist/supervisor.py:238) · [交付收据](/F:/codist/dispatch/DRW-0058/T03/report-r1.md)