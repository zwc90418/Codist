verdict: refactor-single-snapshot

**保留一个 T02，按两步实施，整体验收。** R28 最有区分力的反例是 `document_receipt_inputs` 返回 `ok=True`，但准备展示的 PRD 字节与已验 pin 不符。另一个反例方向相反：输入已经报 `stale`，适配器仍收到 T02。前者要求统一取样，后者要求在传输前设门。只修其中一处，另一处仍成立。[R28 复审](F:/codist/dispatch/DRW-0056/T02/astra-r28.md) · [S4 批准](F:/codist/dispatch/M10/approval-s4.md)

### 1. 单一快照的最小结构与行数

**一次读取的边界是一次生产或一次独立重放。** 每个输入文件在该次操作内只取一份字节，缺件也只判一次。以后独立消费收据时重新装载、重新验证，才能发现落盘后的篡改。最小实现需要三个部件。

| 部件 | 职责 |
|---|---|
| `load_snapshot(ref, binding)` | 本次操作唯一读材料的入口。固定注册事实，对同一缓冲区核对来源类型、`kind/id/rev`、注册内容哈希、pin，以及可用的受信原文 SHA 和长度。候选使用调用方已传入的 `raw`。同一身份收到矛盾绑定时返回 `stale`。 |
| `VerifiedSnapshot` | 持有材料身份、正文或投影类型、`raw/raw_sha256`、解码文本、机器块和一份对象区间索引。展示行、引文归属、消费切片、项摘要和机器事实都从它派生。图纸注册 JSON 和里程碑确认投影只能提供其契约允许的机器事实。 |
| `document_receipt_inputs` 的准备结果 | 使用同一批快照确定直接前驱、计算 `scope/facts`、分出 `inherited/current/missing`、冻结计划。`_hops_preserve_item` 接收已准备的节点序列；执行器接收同一结果。两者都不再按路径补材料。 |

可以撤掉 `_reg_material` 的整条读盘路径，合并 `_verified_registered_doc` 与 `_baseline_block_for` 的来源选择，把 `_verified_pin_map` 缩成 pin 集合与快照绑定校验，把 `_upstream_material_excerpts` 缩成纯选行。保留 `_slice_spans` 的对象边界、重复键／ID 和任务 pin 排除规则，以及 `_hops_preserve_item` 的逐跳判据。还要收掉 `_pins_status → _block_for`、机器事实取数和 `_replay_upstream_lines` 的旁路。尤其是 `read_registered()` 内部已读文件却只返回摘要，调用它再 `read_bytes()` 仍是两次读。[pin 校验](F:/codist/src/codist/review_checks.py:1239) · [展示与前驱加载](F:/codist/src/codist/review_checks.py:1435) · [切片与索引](F:/codist/src/codist/review_checks.py:1523) · [注册件读取](F:/codist/src/codist/review_store.py:1002)

**行数估算，尚无补丁实测。** 当前两种计数均为 `1917/1920`、`477/500`。按替换上述加载、缓存和重放分支估算，`review_checks.py` 可腾出约 90–120 行，快照、三态和版本分流需补约 75–110 行，落点约 **1872–1937**；`doc_review.py` 替换现有失败与计划分支后约 **465–495** 行。前者的估算上沿已越批准线。若复用注册校验确实需要给 `review_store.py` 增加接收已读字节的接口，应先结算写集；该文件不在 T02 已登记的五个文件内。不能靠复制一套注册规则或压行兑付预算。[T02 写集](F:/codist/drawings/DRW-0056.md:430) · [批准预算](F:/codist/dispatch/M10/approval-s4.md:17)

### 2. 派题门放在 `run_document_review` 入口

**是。`document_receipt_inputs.ok=False` 必须导致零派题、零对外发出的 `ASSIGNED_KEYS`、零传输调用、零执行尝试。** 应在索引 `receipt_inputs["artifact"]` 前处理失败，因为解析失败时返回值可能只有 `ok/code/findings`。有完整身份时保留本地失败结果与原始 finding。当前第 434 行的 `and not pending` 正是误派入口。把 `pending` 清空也不够，`_execute_shards` 仍会遍历正文片并对空桶调用传输。[输入失败形状](F:/codist/src/codist/review_checks.py:1870) · [执行入口](F:/codist/src/codist/doc_review.py:404) · [逐片传输](F:/codist/src/codist/doc_review.py:328)

入口统一执行以下规则，业务分流仍由 `document_receipt_inputs` 唯一计算：

- **整轮输入无效**，包括身份或 pin 冲突、三类集合不互斥或未覆盖 scope、已提交计划与快照或预算冲突，直接拒绝。计划冲突独立于继承项数量，只报 `/input/shard_plan`，保留已有分流，不追加“模型漏答”的 coverage finding。
- **输入有效，个别键 `delta_missing`**，保留该键及原因。其余有直接变化证据的 `delta_current` 仍可派；最终覆盖含缺口时整轮失败。仓内已有“REQ-01 缺证、REQ-02 实派”的正反对照。
- **未提交计划**，可从同一快照按本轮预算重建。已有计划则核对正文片、键分配与冻结内容。T03 接 CLI 时应先完成同一前置判定再启动外部探针；T02 服务已接收 `probe_result`，无法撤销调用方先前做过的探测。[计划分支](F:/codist/src/codist/doc_review.py:425) · [混合分流用例](F:/codist/tests/test_doc_review_run.py:3075)

### 3. `baseline_block is None` 的三态

| 已知事实 | 正确结果 |
|---|---|
| 本地前驱正文缺失，已有完整验证节点，恰为 `max(previous_revisions)`，身份相同且无冲突 | **复用节点**的块、原文索引、pin 和项摘要。先用于 `scope/facts`，再分流。现有 rev1→rev2 夹具应得 T01 继承、改了标题的 T02 实派，重放通过。 |
| 没有可用的直接前驱，只有投影，或缺少所需的受信原文绑定 | 依赖该证据的键为 **`delta_missing/prior_evidence_unverifiable`**。不能用隔代端点的差异推出直接变化。若另有证据独立证明直接前驱无此项或该项已变，该键才可进 `current`。 |
| 提供的归档、原文、执行包或节点与受信身份、SHA、长度或注册内容相矛盾 | **`stale`，整轮零派发。** 即使另一个候选来源可读，也不能用它掩盖已观察到的冲突。 |

复用需要两条绑定。第一条从注册事实、内容哈希和 pin 绑定到**正确业务版本**。第二条从宿主独立提供的 `trusted_exec_sha256` 绑定实际 exec 原字节，再以 `exec.artifact`、receipt 的 snapshot SHA／长度核对**当时评审的原文**，并重放作者独立性、答卷、分片和 `covered/clear`。上游材料若要证明历史原始拼写，也需要可追溯的整件原文 SHA；`drawing_hash`、投影 `json_hash`、报告自报的 `materials` 或只覆盖展示片段的请求哈希，都不能单独证明那份历史正文。现行 exec 绑定本体 artifact，尚未直接绑定上游整件原文清单。[前报节点](F:/codist/src/codist/review_checks.py:1758) · [exec 实际字段](F:/codist/src/codist/doc_review.py:383)

顺序必须前移。目前缺前驱 finding 和依赖前驱的事实先生成，节点到后面才被验证。只改第 1840 行仍会被新入口门拒绝。对于显式传 `prior_artifact_raw` 的情况，包声明的 `.raw` 在入口只取一次：必需包文件缺失记缺证，读到的字节与显式 raw 或绑定冲突记 `stale`，一致才把同一缓冲区交内层重放。[提前生成的前驱 finding](F:/codist/src/codist/review_checks.py:1888) · [现有反向断言](F:/codist/tests/test_doc_review_run.py:3922) · [内层重读](F:/codist/src/codist/review_checks.py:1355)

### 4. 历史 `inherited` 按产生该边的受信 exec 分流

先验 exec 原字节的宿主 SHA，再读取 `delta_policy`。`s4-object-v1` 对历史 `current` 和 `inherited` 都用 S4；可识别的旧格式缺字段时，两类都走该历史格式的验证规则；未知值、受信 SHA 不符或新包删字段均拒绝。两条路径都必须核来源报告、receipt、artifact、shard、项摘要、独立答卷及实际派题。**旧边验真成功后，本轮若要继承，仍从真正作答并给出引文的祖先按 S4 逐跳判断。** 旧 `inherited` 行自身没有产生新答卷，不能把它当作新证据起点。[当前只对 `current` 分流的位置](F:/codist/src/codist/review_checks.py:1789) · [无条件执行 S4 的历史边](F:/codist/src/codist/review_checks.py:1797)

固定两份由旧实现产生的完整离线正例，连同宿主 SHA、作者身份和祖先包一起固定：

1. **旧 `current`**：上游前十选行挤出旧引文，旧策略确实重审。断言旧包实际派过该键、原始答卷可回放；下一版对象未变时可按 S4 继承这次真实作答。
2. **旧 `inherited`**：同对象内、引文外发生等价转义，旧策略合法继承。断言历史边验真成功，旧包未派该键；下一版仍须检查从真正作答祖先起的变化。若变化发生在已过的中间跳，保留 `prior_chain_changed_intermediate`，不能把旧包报成 `stale`。

现有测试是改写新分流、删掉新 exec 字段、重算受信 SHA。它可保留作分支测试，不能充当这两份兼容收据。[现有夹具构造](F:/codist/tests/test_doc_review_run.py:5415)

### 5. 正式不拆，T02 内分两步交付

| 范围 | 处置与排期影响 |
|---|---|
| T02 | 内部先做快照与前驱／历史边，再接派题门，可分提交。两步共用同一套真实入口用例，一次 `task.accepted(T02)`。单独受理“S4 判据”无法证明执行器使用了已验字节。 |
| 正式拆为 T02a/b | T02 已派发。amend 冻结原 ID、`traces`、`expected` 和 `done_when.evidence`；不能直接用两个新名替掉它。正式拆分至少需保留原节点、安排合法后继及验收、重接 T03 的 `depends_on` 和 `task_accepted(T02)`。`repair` amend 的新增任务类别也受限。两部分在这条链上仍须串行。[冻结规则](F:/codist/src/codist/drawing_schema.py:791) · [repair 限制](F:/codist/src/codist/drawing_schema.py:937) · [T03 前置](F:/codist/drawings/DRW-0056.md:463) |
| T03 与 M10B | T03 承担四类真实 CLI、发布失败落点、注册消费与旧入口退役。M10B 还有依赖该执行面的 PRD rev53、真实 RUN 和 plan 重钉。正式拆分会增加一次图纸与验收交接，没有证据表明它能提前这些后继。评估器集成沿用原待办范围。[图纸待办对照](F:/codist/drawings/DRW-0056.md:27) · [M10B 交接](F:/codist/dispatch/M10/HANDOFF-SUPERVISOR-r4.md:42) |

**不拆任务的副作用较小。** 预算另行结算：S4 批准的是 **1920/500**，注册图纸仍写 **1817/400**。督导按批准文件办理 amend 或合同结算；语义批准本身不能作为原硬顶已通过的收据。[图纸硬顶](F:/codist/drawings/DRW-0056.md:36) · [批准范围](F:/codist/dispatch/M10/approval-s4.md:17)

### 6. 最小实施清单与收口判据

1. **先固定会失败的入口用例和两份旧包。** 所有用例走 `document_receipt_inputs → run_document_review`；产生收据的再走 `verify_document_receipt`。适配器分别记录传输调用次数、尝试数和实际收到的键。仅断言 `assigned == []` 抓不到空桶调用。
2. **替换加载与前驱选择。** 建议新增 `test_pin_snapshot_read_once`，让同一路径第二次读取立即失败，核对展示、索引、facts、分片与材料 SHA 都来自首份字节。扩展 `test_delta_drawing_projection_is_not_source`，覆盖正本已升版、归档同内容异原文、有／无受信 SHA，以及“有已验前驱则 T02 实派、无前驱则缺证”。显式传 raw 和仅从包取 raw 两种入口都测缺件与篡改。
3. **接统一派题门与历史版本分流。** 建议新增 `test_invalid_inputs_make_zero_transport_calls`，覆盖非法 T01 pin 同时 T02 已变、早期失败缺 `artifact`、冻结计划冲突且继承集合分别为空／非空。再用 `test_legacy_current_receipt_replays`、`test_legacy_inherited_receipt_replays` 锁住两代策略。P3 负例逐一断言缺失键、finding 码和路径。
4. **用原合同结算。** 跑 T02 的 C-01～C-04、整个 `tests.test_doc_review_run`、R27 六组关联回归、`codist.arch check` 和行数复量，独立复审后受理。T03 再以 `review run --type drawing` 等四类真实入口生成正式包，由注册门拒绝篡改件。[原四项验收](F:/codist/drawings/DRW-0056.md:251) · [R27 回归收据](F:/codist/dispatch/DRW-0056/T02/report-r27.md)

**下一轮可以提交一次完整修复，现有证据不足以承诺一次收口。** 排期仍取决于三件可核查的事：两类旧包能否取得、历史上游原文能否绑定到受信 SHA、共享注册读取接口及最终行数能否在写集和合同内结算。本次只读核对了源码、评审和行数，未运行测试。**19/19、159/159** 是 R27 的既有收据。