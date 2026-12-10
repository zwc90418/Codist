# DRW-0064/T01 第四次有界修复与官方评审提示词链接化裁决

## 结论

操作员已于 2026-12-10T01:12:36+08:00 授权一次有界修复，并额外要求优化官方评审提示词。本轮只关闭已确认的 F-01–F-04、纠正 F-02 的错误测试预期、补真实语义覆盖门，并把大型 baseline 评审提示词改为文件链接表达。

本裁决不是受理，不授权 T02、P2 豁免、C-01 证据豁免、REQ/AC 变更、ARCH/图纸/pin 变更或 Git 写入。若本次唯一一次官方 HostReview 仍不通过，停止后续修复与调查，只向操作员报告判断与信心变化。

## 授权与证据

- 操作员原话与边界：`dispatch/M10/operator-authorizations.md` 2026-12-10T01:12:36+08:00 节。
- `capability_ref = operator@2026-12-10T01:12:36+08:00:t01-fourth-bounded-repair-prompt-links#DRW-0064/T01`。
- 上一轮正式报告：`reviews/D-8aace9bf4b3446e7b2d712757c0791d1.json`，P0=0/P1=2/P2=3/P3=1。
- 独立调查：`dispatch/M10/investigation-t01-hostreview-r3.md` 与 `dispatch/M10/investigation-t01-hostreview-r3-agy.md`。
- 共同根因：业务前件、幂等/后缀判断、写盖章与写后结算未强制消费同一锁内可见视图；第三轮三集合门只证明写点/入口计数，未证明真实入口执行了对应写点与副作用。

## 修复范围

### F-01：派工影响面门消费同一可见前缀

- `dispatch.impact_gate` 增加可选事件视图参数；调用方提供视图时不得重读物理全链。
- `_request_gates` 把已取得的 `visible` 传入，覆盖一次性、常驻与 dry-run 路径。
- 独立直调保持兼容；物理头仍只用于 CAS/一致性，不用于选择影响面结论。

### F-02：终态写后先验可见，再清 active 与结算

- 静默/超时回收追加 `dispatch.ended` 后，必须按写后有效时间复核终态可见性；不可见时保持 `active`，不结算预算、不更新冷却、不停止循环。
- 正常完成路径不得在 `_finish_terminal` 确认可见前清空 `active`。
- `_finish_budget` 的孤儿判定消费当前可见前缀，不得让隐藏终态提前结清。
- 修正 `tests/test_ledger_time_view.py` 的 `historical_barrier` 错误预期：首次 tick 返回 `in_flight`，推进至屏障时间后只结算一次并写一条 `dispatch.ended`。

### F-03：review tick 锁内单时点判退避与盖章

- 有账本时先取得账本锁，再在锁内取得唯一 `gate_view`；生效后忽略 `review-clock.json`，用同一次锁内时间判 `next_due` 并落账。
- 生效前保留显式 `--at` 与 `review-clock.json` 兼容，但判门和盖章必须使用同一锁内时点。
- 去重消费可见前缀与物理后缀分类；不得锁外先定 due、锁内仅盖章。

### F-04：grant 撤销保留物理后缀并 CAS

- `GrantCli.revoke` 同时消费 `visible` 与 `physical`，按规范 `grant_id` 识别隐藏同键撤销。
- 隐藏同键必须零追加并返回既有撤销拒绝语义；冲突后缀拒绝或延期，不得重复落账。
- 追加继续使用物理头 CAS。

### 真实语义覆盖门

- 在既有 `tests/test_ledger_time_view.py` 建立受影响入口登记，至少覆盖 `dispatch.once/start_dispatch`、`supervisor_wake._poll/_finish_terminal/_finish_budget`、`review.command_tick`、`grant.revoke`。
- 每个登记项必须绑定真实入口测试，断言：前件来源、实际写点/副作用、隐藏同键或屏障重入、写后可见性、CAS/零重复。
- AST 门须能拒绝以下反模式：登记入口把 `gate_view()` 的 `visible` 或 `physical` 丢弃；锁内子门重读物理全链；锁外判退避而锁内另取钟；写后未验可见即结算。
- 禁止用 mock 掉核心门禁/去重逻辑的测试充当语义覆盖。
- 调查列出的 8+ 其它入口只做只读反例探针；若探针证实清单外第五处独立生产缺陷，立即停止并报告，不临时扩包。

## 官方评审提示词链接化（唯一额外影响面）

只允许修改 `src/codist/review_lenses.py` 与 `tests/test_review_lenses.py`：

1. 仅对大型 baseline 提示词（diff 超过 64 KiB）压缩序列化载荷；delta 保持原样，避免破坏增量行号校验。
2. 压缩方式：只把完整 diff 替换为 `{path, sha256, bytes_len}` 仓库相对文件链接，并指向 `dispatch/<task>/review-brief.md`；`changed`、`declared`、`traces`、`code_facts`、规则与作答 schema 全部保留。`sources` 本就不在 prompt context 中，不得改动持久化 sources 或报告绑定。
3. 完整 diff 仍保留在 `ReviewLenses.context` 供机器评测与报告绑定；只压缩发送给模型的文本，不改变 finding 码、覆盖要求、结论判定或报告验证。
4. 提示词明确要求 reviewer 读取链接 diff 与 brief 并核验 SHA-256，不得仅凭链接名判断；未读取或无法读取时按现有缺失证据规则处理。现有 schema 不能机器证明 reviewer 确实读过链接，此残余风险须如实披露，不为本轮新增作答契约。
5. 测试必须证明：大型 baseline prompt 不含完整 diff 正文但含精确 path/hash/bytes 链接与 brief 链接；`ReviewLenses.context` 未被压缩；小型 baseline 与 delta 行为不变；正式评测仍消费完整上下文。
6. 不得修改 `review_channel.py`、`review_report.py`、`.codist/agents.json`、评审梯子或其它提示词逻辑。

官方 HostReview 的 `codist.review` 从已提交 HEAD 的快照启动，工作树中的提示词 runtime 修改不会进入评审进程。因此实施段核验后，督导只对 `src/codist/review_lenses.py` 与 `tests/test_review_lenses.py` 做一次精确本地提交，使提示词优化进入 HEAD；不得暂存或提交其它 WIP，不 push、不更新 PR、不受理 T02。该提交是本轮提示词优化的必要交付机制，不改变累计评审基线 `2246982d`。

督导在复核段创建简短 `dispatch/DRW-0064/T01/review-brief.md`，用链接说明授权、前报、两份调查、F-01–F-04 修复落点、证据索引与 F-05 真实状态；不复述大段原文，不指示 reviewer 忽略任何 finding。

## 写集与预算

默认且原则上只允许以下 8 个路径：

- `src/codist/dispatch.py`
- `src/codist/supervisor_wake.py`
- `src/codist/review.py`
- `src/codist/grant.py`
- `src/codist/ledger_time_view.py`
- `tests/test_ledger_time_view.py`
- `src/codist/review_lenses.py`
- `tests/test_review_lenses.py`

其中 `review_lenses.py` 与 `tests/test_review_lenses.py` 是操作员本次明确授权的未声明实际写集扩张，收据必须实名披露。不得新增生产模块或测试文件，不改 ARCH、图纸、PRD、plan pin、通道配置或 Git。

行数硬约束：`dispatch.py ≤791`、`supervisor_wake.py ≤400`、`review.py ≤2090`、`grant.py ≤400`、`ledger_time_view.py ≤400`、`review_lenses.py ≤400`。不得分号压缩、删注释、删既有断言、加 skip/expectedFailure 或放宽校验器求绿。

## 证据与验收

实施 worker 必须：

1. 先为 F-01–F-04 与错误测试预期补真实红测并保存原始输出，再改生产。
2. 跑受影响入口的真实红/绿/重入测试、提示词链接化测试、C-02–C-08、架构/棘轮/规则检查；不得跑全量 `unittest discover`。
3. 保存行数、单函数长度、LF、零新增分号、实际写集与受保护对象零漂移证据。
4. 不请求 HostReview，不写 canonical `report.md`、`review-request-*`、`review-result-*`、`code-bundle.json` 或 `task.diff`；只写本运行目录证据、`blocked.md`/`terminal.json` 与实施收据追加节。
5. 若必须越出上述 8 路径、出现第五处独立缺陷、无法守行数、提示词压缩破坏校验或 C-01 被要求标 verified，立即停止并返回 `propose_pending`。

督导核验后重建相对 `2246982d25847e6772893d561e75bcba52f85963` 的累计包。旧 30 路径加本轮提示词两路径，预期累计 32 路径；最终以实测非空差异为准。只派一次零改动官方 HostReview。

## 止损

- F-05/C-01 历史红证仍 open；不得伪造关闭。
- 若 P0/P1=0 但 F-05 仍 open，不自行受理，向操作员报告真实状态。
- 若本次官方评审仍不通过，按操作员要求停止后续修复与调查，只报告对本次修复的看法与未来信心变化。
- T01 尚未受理；PR #6 未更新、不合并；T02 未授权。
