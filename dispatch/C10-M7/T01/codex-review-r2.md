**P0**　未发现。

**P1 · r2 放宽了施工根目录的漂移判据。** `skill_drift` 在整个 `worker/` 消失时直接返回 `[]`。一个原本四类齐全的施工仓库，如果只丢了 `worker/`，其余 skills 检查仍可全部通过。反过来，若保留 `worker/` 而丢失 PRD skill，doctor 会用通用的 `E_FIELD_MISSING` 拦住，但缺少图纸要求的 `E_DOCTOR_MISSING` 漂移项。旧夹具需要兼容，施工轮读不到清单则须按漂移处理。修复应区分这两种适用场景，并通过 `check_skills` 验证完整施工根分别丢失两项时的结果。[图纸 §6](F:/codist/drawings/DRW-0020.md:230) · [提前返回](F:/codist/src/codist/worker_config.py:149) · [doctor 缺片判据](F:/codist/src/codist/doctor.py:728)

**P1 · 新字段进入实际派发记录的证据缺失。** 生产 `dispatch.request` 直接写入 `requested_payload(spec)`，其中没有三个派发轴和 `worker_md`。`Types.test_c3` 与 `PromptDocs` 能读回这些字段，是因为测试辅助函数自行合并 `fields`、写提示词并追加事件。即使生产入口始终遗漏这些字段，两组测试仍能绿。应让测试调用实际产生新式 `dispatch.requested` 的入口，再从账本断言 AC-165/c3、AC-172/c1 和 c4。[生产写入点](F:/codist/src/codist/dispatch.py:351) · [测试写入点](F:/codist/tests/test_worker_contract.py:489)

**P2 · AC-172/c2 证明了旧记录保留，尚未证明旧哈希与旧字节绑定。** 改一行后，测试比较两次摘要，读回两条事件，并确认旧提示词文件未变。它没有从第一次派发保存的内联字节重算摘要，与第一次 payload 的 `worker_md.sha256` 比对。独立的错哈希负例使用的是本次生成的字符串。补上历史快照的正反断言，并把两次实测摘要列入收据，即可补齐这条证据。[历史用例](F:/codist/tests/test_worker_contract.py:538) · [错哈希用例](F:/codist/tests/test_worker_contract.py:574) · [收据要求](F:/codist/drawings/DRW-0020.md:929)

**已核实**

- 四类与写权来自同一张只读映射，未知类型和不匹配制品在读取 md 前即被拒。加载器按原始字节计算 SHA-256，保留全文，缺文件返回 `None`，不读时钟。四份 md 均服从代码门禁。[映射与拒绝](F:/codist/src/codist/worker_config.py:32) · [加载与内联](F:/codist/src/codist/worker_config.py:72)
- 账本只为 `requested` 增加五个可选键，保留旧必填键、未知键拒绝及 `ended` 形状。`worker_md` 只接受 `null` 或仅含 64 位十六进制 `sha256` 的对象。[事件形状](F:/codist/src/codist/ledger_shapes.py:213) · [嵌套校验](F:/codist/src/codist/ledger_shapes.py:384)
- 三个已列漂移反例都经过真实 `check_skills`，只有“映射多一类”使用 mock 注入输入。另有用例调用 `doctor.main --skills` 并断言退出 2。已有日志记录合同 **12/12**、旧回归 **129/129**，同一探针在未实现基线退出 **1**、在实现工作区退出 **0**。本次按要求未复跑套件。[三类反例](F:/codist/tests/test_worker_contract.py:425) · [CLI 断言](F:/codist/tests/test_worker_contract.py:466) · [证据索引](F:/codist/dispatch/C10-M7/T01/receipt.md:80)

已跟踪差异仅涉及授权的三个文件，暂存区为空，未见注册图纸或账本差异。只读快照无法把其他未跟踪文件归因于 T01。本次未改文件，目标报告仍为空；本回复即复审正文。

REVIEW: block