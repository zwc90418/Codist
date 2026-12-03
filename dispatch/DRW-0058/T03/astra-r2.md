verdict: fail

**T03 仍可把没有使用前报的 baseline 报告受理为 `accepted`。** R2 已堵住仅靠 `submission` 事后补摘要的路径，但新增正例在 D2 准备期写入绑定后，生成报告时仍未传入前报，最后却断言受理成功。另一个阻断点是，前报复核发生在 `accept_code` 返回前，真正追加 `task.accepted` 的两个督导入口都没有消费这次复核结果。[正例](/F:/codist/tests/test_m10_cross_dispatch.py:299) · [报告生成夹具](/F:/codist/tests/test_m10_cross_dispatch.py:79) · [受理返回](/F:/codist/src/codist/submit.py:771)

### P0

未发现 P0。

### P1

1. **运行绑定可事后补造，真实绑定也不能证明本轮做了 delta。** 受理会核对当前任务、派发 ID、完整生命周期及最近前报的五字段摘要。缺口在于哈希的方向：绑定文件引用一个早于当前请求的真实账本哈希，账本中的请求和启动事件却没有钉住这份文件。有该目录普通写权限的提交方，可以在评审结束后创建一份内容相符的绑定，通过同一读取校验。即使绑定确实提前写入，现有验收也只检查本轮报告的派发与轮次，D2 的 baseline 正例仍会通过。常驻督导的实际启动路径直接写 `requested` 和 `started`，没有调用持久化选择器。最小修法是将前报摘要纳入派发前生成、由既有 `prompt_sha256` 钉住的运行输入，受理时再与实际评审消费的前报收据比对。当前评审器要求前报属于同一派发，跨派发消费接线落地前，这个 baseline 用例应判拒绝。[绑定读取](/F:/codist/src/codist/cross_dispatch_prior.py:435) · [报告核验](/F:/codist/src/codist/cross_dispatch_prior.py:538) · [真实派发](/F:/codist/src/codist/supervisor_wake.py:379) · [评审器限制](/F:/codist/src/codist/review_lenses.py:223)

2. **“已进账或已有报告不得补写”在并发下不成立。** 选择器先读账本、扫描报告，之后写入函数沿用旧快照。快照读取后若当前派发入账，写入仍可成功。两个写者也可同时观察到目标不存在，随后各自执行 `os.replace`，后写者覆盖先写者。同进程的两个调用还共用只含 PID 的临时文件名。最小修法是在派发请求的账本临界区内复核并登记绑定，使用独立临时文件和禁止覆盖的发布操作；报告发布与派发准备还需共享可核验的任务版本或锁。仅给文件设置只读属性无法证明生成时序。[读取快照](/F:/codist/src/codist/cross_dispatch_prior.py:495) · [禁止补写检查](/F:/codist/src/codist/cross_dispatch_prior.py:383) · [文件发布](/F:/codist/src/codist/cross_dispatch_prior.py:399)

3. **前报在最终落账前仍可失效。** `accept_code` 释放账本锁后才返回 `prior`。唤醒督导只比较本轮 `report_sha256`，随后另行加锁追加事件；其 `digests` 只有信封、收据和本轮报告。独立裁决入口同样只保留本轮报告引用。最直接的反例是，在 `accept_code` 返回后、本轮 `task.accepted` 追加前发布本派发的下一轮报告：三个原文件均可保持不变，旧轮仍可落账。替换前报也有同一窗口。新同任务 `dispatch.requested` 在唤醒路径另有账本漂移保护，不能据此断言所有新派发都能穿透。最小修法是把预期前报和本轮轮次带入两个实际追加入口，在提交临界区消费，并让报告发布遵守同一锁或版本检查。现有竞态测试在 `resolve_acceptance_basis` 内注入变化，早于这个窗口。[唤醒受理与追加](/F:/codist/src/codist/supervisor_wake.py:317) · [摘要清单](/F:/codist/src/codist/supervisor_wake.py:299) · [账本漂移检查](/F:/codist/src/codist/supervisor_wake.py:366) · [独立裁决](/F:/codist/src/codist/supervisor.py:227) · [测试注入点](/F:/codist/tests/test_m10_cross_dispatch.py:620)

### P2

1. **适用契约在无图纸生命周期的兼容路径上受工作树支配。** 提交方单改自报的图纸 pin 不能跳过核验。任务来自与收据、请求绑定的制品路径；已有 `drawing.validated` 时，后续 `resolve_acceptance_basis` 还会校验图纸 ID、版本、哈希与任务。缺口限于没有 `drawing.validated` 或 `drawing.activated` 的历史：此时依据函数允许返回 `None`，而 REQ-202 开关已经由当前 Markdown 决定。同一份提交，在夹具中仅改图纸正文就能从接受变为拒绝；在该兼容路径上也能反向切回，或让旧任务被未注册草稿误伤。最小修法是先解析与派发对应的已验证图纸 pin，再据其任务声明决定是否启用；无图纸生命周期的旧任务保持明确的兼容行为。回归用例应包含真实注册事件和正文漂移。[收据绑定](/F:/codist/src/codist/submit.py:223) · [开关取值](/F:/codist/src/codist/submit.py:748) · [注册与兼容分支](/F:/codist/src/codist/closure_policy.py:165) · [同一提交切换图纸](/F:/codist/tests/test_m10_cross_dispatch.py:502)

2. **半截派发反例已关，失败派发仍可贡献前报。** 缺 `requested` 的 ID 不进入枚举；重复或倒序 `ended` 会被生命周期解析器拒绝；只有 `requested` 或缺 `ended` 的派发，即使作为当前 ID 传入，也不会贡献自己的报告。有合法更早报告时，选择器仍可返回那份更早报告。剩余问题是 `eligible` 只检查三个事件存在：若某派发已发布正式报告，随后以 `timeout` 或非零退出结束，该报告仍可成为下一派发的最近前报，公开核验也认这个 ID 具备资格。正常提交收据已经要求 `returned` 且退出码为零。最小修法是明确失败轮的前报资格；若沿用提交成功口径，选择和核验应复用同一成功谓词，并覆盖“先发布、后超时”。[资格判定](/F:/codist/src/codist/cross_dispatch_prior.py:181) · [重复与倒序拒绝](/F:/codist/src/codist/worker_runtime.py:100) · [既有成功口径](/F:/codist/src/codist/submit.py:74)

3. **新增的 ID 长度限制拒绝合法派发。** `dispatch.py` 允许 `D-` 后接最多 64 个字符，前报模块把整个 ID 限为 64 个字符。`D-` 加 63 个字母即可通过派发和评审运行目录校验，却在 REQ-202 首轮的选择或受理入口报 `E_FIELD_OUT_OF_RANGE`。最小修法是复用正式派发 ID 校验，并覆盖总长 65、66 的合法输入。[派发规则](/F:/codist/src/codist/dispatch.py:43) · [前报规则](/F:/codist/src/codist/cross_dispatch_prior.py:32) · [评审路径规则](/F:/codist/src/codist/review_lenses.py:95)

### P3 与范围

**修复派工书的行数预算满足，注册图纸的净增预算仍超出。** 实读四文件为 597、826、782、845 行。相对图纸上限，`cross_dispatch_prior.py` 超 197 行（597/400），`dispatch.py` 超 27 行（826/799），`submit.py` 超 56 行（782/726）。派工书已批 600/900/800，并明确由督导后续结算 ARCH；交付收据所列 `arch check` 仍为退出码 1。对照 HEAD，`requested_payload` 至派发执行段一致，未见 T03 改动派发事件形状、code 三栏或 `exits[]` 语义。[注册图纸](/F:/codist/drawings/DRW-0058.md:1015) · [修复授权](/F:/codist/dispatch/DRW-0058/T03/prompt-repair-r2.md:5) · [ARCH 收据](/F:/codist/dispatch/DRW-0058/T03/report-r2.md:41) · [三栏与退出断言](/F:/codist/tests/test_m10_cross_dispatch.py:721)

### R1 八项对照

| R1 项 | R2 判定 | 源码复核结果 |
|---|---|---|
| P1-1 前报绑定 | **未关** | 仅提交摘要会被拒。可写旁文件仍能事后补造，提前绑定的 baseline 仍获受理。 |
| P1-2 历史注入 | **已关** | 四个公开入口均无 `events=`；选择、公开核验自行读已验证账本，受理复用快照的函数已收私有。[选择](/F:/codist/src/codist/cross_dispatch_prior.py:495) · [公开核验](/F:/codist/src/codist/cross_dispatch_prior.py:563) |
| P1-3 半截派发 | **原反例已关** | 当前序号与前报资格已分离。失败 `ended` 的相邻缺口见 P2-2。[候选筛选](/F:/codist/src/codist/cross_dispatch_prior.py:279) |
| P1-4 旧任务兼容 | **部分关闭** | 普通旧任务在两种督导提交形状下，有前次报告也可接受；正常 ID 的无前报首轮也可接受。夹具没有验证注册图纸边界。[旧任务](/F:/codist/tests/test_m10_cross_dispatch.py:489) · [首轮](/F:/codist/tests/test_m10_cross_dispatch.py:702) |
| P2-1 正式报告识别 | **已关** | `reviews/` 直接子文件按 `@2`、`code`、任务和运行证据核验。合法 `.review.json` 可选；非 code、占位及旧 schema 不入选。正式报告还须与持久化候选字节一致。[筛选](/F:/codist/src/codist/cross_dispatch_prior.py:209) · [候选字节核验](/F:/codist/src/codist/review_report.py:213) |
| P2-2 落账竞态 | **未关，列 P1** | 第二次核验覆盖 `accept_code` 函数内的变化，未覆盖函数返回至真实事件追加的窗口。 |
| P2-3 结构化错误码 | **已关** | 薄入口保留 `DispatchError.kind` 并透传 `.code`，C-07/C-08 直接断言该字段。[异常映射](/F:/codist/src/codist/dispatch.py:784) |
| P2-4 `prior.path=null` | **已关** | 空路径显式抛 `E_FIELD_OUT_OF_RANGE`，提交断言与持久化绑定共用同一校验。[路径校验](/F:/codist/src/codist/cross_dispatch_prior.py:147) |

本次仅作只读源码复核，未运行测试、未写文件。14/14、53/53、10/10 和 `git diff --check` 的结果引用督导侧证据。