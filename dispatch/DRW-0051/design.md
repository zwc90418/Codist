# DRW-0051：M10A 第四张图——运行期缺陷清偿

> 候选正本，未签署、未登记。范围仅 `REQ-196` / `AC-222`，PRD rev51、ARCH rev56；以下是施工判据，不是已修或已验收声明。

## 施工与验收边界

- **T01 摘要。** `closure._collect` 经 `closure_model.evidence_digest(entries)` 生成新公开 `digest` 和新事件的证据摘要。按 `kind/drawing/task/id/cmd/expect_exit/actual_exit/self_skipped` 白名单规范排序后哈希；`cmd` 取声明命令（保留 `{python}`）而非实际 argv。排除 `output_sha256`、`content_sha256`、工作目录、随机或绝对路径、时间戳和 stdout/stderr。输出哈希与 `content_digest` 仍可作证据内容诊断，不是稳定收口摘要。历史事件原字节保留，沿原投影重算且确与旧冻结摘要相等才允许旧摘要兼容；不把旧投影回填到新公开 `digest`。同一临时树两次真实执行只读 check，改变不影响退出语义的输出噪声、执行目录名或时间，原样逐字比较 `digest`；再改变有效退出码核对摘要变化和真实缺口；JSON 退出 2 且含真实缺口，文本对无结构化 code 的缺口显示既有 E_MILESTONE_NOT_READY。另验证历史比对、重复确认不追加既有相同事件。
- **T02 隔离。** 测试包共享 fixture 在导入用例前安装一次 Python open 审计门；按解析后的真实路径拦仓根 `ledger/` 和 `drawings/` 的读取，含相对路径、大小写与路径别名；拦截 `open`、`Path.open`、经 `Ledger.verified_events` 的读取，抛带 `E_PORT_PATH` 的拒绝并使未预期的读取导致用例失败。`setUp` 用合成根和哨兵来触发门，不读取真实正本；独立临时/fixture 根只要不别名到正本依然可读。独立 Python 测试子进程同样经过测试初始化；给运行产品命令的子进程显式传独立临时根。已有隔离用例全绿，另在可读夹具跑真实 closure check；不以 mock Ledger 代表通过隔离门。
- **T03 关图包。** 活动图的收口任务已受理、图尚未关时，包给 `{python} -m codist.drawing close drawings/<DRW>.md --reason <reason> --capability-ref <capability_ref> --root .`，由有权操作者补入真实原因和授权引用；队列耗尽且候选图均已关时给 `{python} -m codist.closure confirm --milestone <milestone> --root . --json`。`close_command` 只投递，不自动执行。两条 close 路径共享一个调用点逻辑，均使用该 tick、同根的真实只读 `closure check --milestone <milestone> --root . --now <tick-at> --json` 结果；绑定验证 head，若检查期间 head 变动不宣称已核实，不持账本锁。复用 wake 既有子进程能力，设置有界超时（最多 30 秒）；queue 接收数据纯组包，不反向依赖 service。无缺口为 `gaps: []`；真正有缺口为 `gaps: [<closure gap>, ...]`，逐行透传 subject、detail、level 及实际存在的 code；不为无 code 的既有缺口伪造字段。当前图尚未关可以先用图级命令，不当作探测失败；里程碑级非空先处理缺口。检查超时、无有效结构或结果与退出码不一致时为 `gaps: null`、`E_SUPERVISOR_WAKE_INVALID`、仅提示 inspect，不伪装无缺口；不发 `missing_projection`。离线用可验证的临时根取实际 check 输出，验证空、非空、未核实三态及两条真实发布路径；不运行包内写命令。
- **T04 TLS。** `doctor --preflight <mode> [--json]` 在 `review-model` 后增加 `review-tls`，只读诊断当前角色生效且配置为 TLS 的评审通道。对已有传输做带正常证书校验的握手探测（单通道最多 3 秒，整项最多 10 秒）；本地或无需 TLS 明确报告不适用。区分类型化证书或 TLS 握手错误与认证、一般连接或未知失败；不把后者误报为证书，亦不伪称健康。TLS 失败通过既有逐项报告给 `ok:false`、`E_FIELD_OUT_OF_RANGE`、退出 2 以及可执行的换已配置通道或离线评审办法。文本及 JSON 只给净化状态，不打印原异常中的地址、路径或凭据。不改证书、信任库、校验开关或配置，不派工或发布评审。离线注入 TLS 证书错误、握手错误、成功、无需 TLS 和普通错误，实查零写入。
- **T05 用例。** 只建 `tests/test_m10_runtime.py` 的 `RuntimeDefects` 和四个 PRD 方法。T01–T04 先各自用现有测试模块的局部回归交付，不能等 T05 才有证据。T01 为唯一入口，T02/T03 消费其真实收口检查；T04 依赖 T01 仅为统一入口的排程约束，不构成生产依赖。T02 的测试入口 EP-03 通过显式边接入，按该入口的 created_by 定位 T02；@7 有序 resolution_by 不计 entrypoint 节点本身。测试入口不是生产模块；五个被写生产模块均是 ARCH 既有项，不新增生产模块，不改层、白名单或 ADR。对基线豁免文件的增长，施工前由督导复量、核准逐文件额度；候选不是授权。

## 待办对照

| 待办 | 本图处置 |
| --- | --- |
| M2 图纸可执行性、逐 case 追溯及正反接线 | 本图落实写集、证据与有序入口解析；不重开 M2 输入面的其他缺口和历史机制。 |
| M10 运行期四项验收 | T01–T04 分别施工；T05 执行四个原命令，尚待验证。 |
| D1–D12 其余项；0.1.0 除记档顺延项外无已知 P1 | 由 M10A 收口台账逐条核对修复证据或顺延记录；本图不伪造断言、不声称已修。 |
| M2 其他未完项、M9 已登记的运行欠账及其他 M10 需求 | 超出唯一范围，留原里程碑归属。 |
