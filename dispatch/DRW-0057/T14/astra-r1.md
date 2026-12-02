verdict: fail

1. **真实消费路径 vs 夹具代证**
- 注册：生产路径是真实接线。`drawing.py:365` 的 `check_file(register=True)` 调用 `gate_adjudication.fold_drawing_findings`；C-26/C-27 通过 `drawing register` CLI 进入。
- 关图：生产路径是真实接线。`drawing.py:1153` 在账本锁内调用 `verify_drawing_close`；但存在下述 stale-memory/TOCTOU 漏洞。
- 收口：生产路径是真实接线。`closure.py:1105` 在 findings 形成后、`apply_milestone_waivers` 前调用 `fold_milestone_findings`；C-26 使用 `check` 与 `confirm`，C-27 使用 `check`。
- 债务：生产调用链是 `_reconcile` → `_disposition` → `decide_debt`，但测试只直接调用私有 helper：`tests/test_m10_adjudication.py:297` 与 `tests/test_m10_adjudication.py:362`，没有跑 `closure_debt.check`/CLI 的完整对账路径。
- C-26/C-27 都没有做到“同一隔离夹具、同一事件链、四入口端到端”：C-26 在 `tests/test_m10_adjudication.py:251` 新建 `m_root`，注册/关图在 `self.root`；C-27 也在 `tests/test_m10_adjudication.py:323` 新建独立 `m_root`。因此只能证明各入口局部行为，不能证明同一账本事实贯穿四条消费路径。

2. **契约精确性**
- `finding.adjudicated@2` 的 payload 由 `ledger_shapes.py:404` 与 `gate_adjudication.py:96` 双重约束，严格接受六个顶层键：`schema`、`source`、`code`、`ruling`、`reason`、`artifact`。
- 额外键、`fid`、`verdict` 均会被拒绝；`ledger_shapes.py:464` 仅在存在 `schema` 时切换到 `@2` 形状，实现了显式分流。
- v1 形状仍保留在 `SHAPES["finding.adjudicated"]`；`review_debt.adjudicated_ids` 仍只读取 `fid`，所以合法 v1 消费不受影响，@2 不会污染旧索引。
- `ledger_core.py:409` 将该事件的 payload/schema 拒绝统一为 `E_LEDGER_SCHEMA`，符合委托要求；`ledger verify --full` 的静态调用路径也仍使用同一形状表。
- 这部分未发现阻断性契约缺陷。

3. **proof 哈希 vs 制品哈希**
- `closure_debt.py:300` 只用 `_proof_file` 校验 proof 文件自身哈希。
- `closure_debt.py:301` 重新通过 `_live_artifact_hash` 计算当前磁盘制品哈希，随后 `closure_debt.py:302` 交给 `gate_adjudication.decide_debt`。
- 因此没有发现把 `evidence["sha256"]` 直接当成 `artifact.hash` 的实现。
- 正常调用路径中，制品改一个字节而 proof 不变时：
  - 注册因最新注册哈希不匹配而阻断；
  - 关图因当前图纸哈希不匹配而阻断；
  - 收口因当前 drawing hash 与注册事件不匹配而阻断；
  - 债务因 `_live_artifact_hash` 与裁决 artifact 不匹配而阻断。
- 但关图存在第 7 项所述的竞态漏洞，因此不能宣称“所有时序下”都可靠失效。

4. **操作员授权唯一绑定**
- `ledger_shapes.py:351` 登记 `scope.kind="gate_adjudication@1"`，并要求 `artifact`、`code` 两键。
- `gate_adjudication.py:85` 校验 artifact 引用格式、64 位小写哈希及机器码格式；不可裁决码也会在 scope 层拒绝。
- `gate_adjudication.py:159` 至 `gate_adjudication.py:177` 校验 supervisor 发起、对象、artifact 引用、code、授权字符串、有效期、撤销状态、裁决发生前的序列与时间。
- `gate_adjudication.py:172` 明确要求匹配授权恰好一条；零条或多条均拒绝。
- 事后补签同时受 `grant["seq"] >= adj_seq` 和 `grant_at <= adj_at` 约束，不能补签追认。
- 这部分满足要求，前提是调用方传入的是已由账本验证过的事件集合。

5. **四类不可裁决闭集与防绕过**
- `gate_adjudication.py:21` 至 `gate_adjudication.py:60` 建立四类闭集。
- `E_PRD_HASH_MISMATCH` 位于制品哈希绑定类；`E_CAPABILITY` 位于认证/capability 类；`BLOCK_VERDICT_CONFLICT` 位于 REQ-178 禁区类。
- `gate_adjudication.py:65` 同时检查 code、`finding.code`、`original_code`、`underlying_code`，以及 category/rule/zone/path/message/detail 等底层元数据。
- 伪造 `fid` 或自由文案会先被 `gate_adjudication.py:114` 的 code 正则拒绝；别名码和改文案由底层 token/metadata 检查拦截。
- 静态审查未发现可通过换别名、改文案或伪造 fid 绕过四类闭集的路径。

6. **待办、升级、校准与幂等回放**
- `gate_wrong`：`gate_adjudication.py:348` 至 `gate_adjudication.py:356` 逐笔生成 todo，包含 `owner` 与 `due`。
- 同码累计达到三次时，`gate_adjudication.py:366` 至 `gate_adjudication.py:378` 生成简报升级。
- `review_wrong`：`gate_adjudication.py:358` 至 `gate_adjudication.py:364` 只生成 rubric calibration，不进入 gate todo，也不通过 `decide` 解除阻断。
- 重复回放通过 `_valid_v2_records` 的 seq/code/artifact 去重，不写事件；测试也覆盖了重复列表不重计。
- 但是 `supervisor_brief.py:196` 至 `supervisor_brief.py:200` 虽然收集并保存了 `rubric_calibrations`，`render_brief` 的 `adj_items` 在 `supervisor_brief.py:217` 至 `supervisor_brief.py:220` 只消费 escalation 和 todo，未消费 calibration 投影。当前简报最多通过通用 `finding.adjudicated` decision 显示 reason，不会明确展示 rubric calibration。该消费链不完整。

7. **架构纪律、纯函数边界与隐藏漏洞**
- `gate_adjudication.py` 只导入正则、集合、datetime 和 domain helper；未发现文件 I/O、账本 append、墙钟读取或 CLI 调用。
- 未注册先关图会在 `drawing.py:1155` 至 `drawing.py:1157` 被拒绝，不能直接写 `drawing.closed`。
- 关键漏洞：CLI 在 `drawing.py:1501` 先读取 drawing，随后 `close_drawing` 在 `drawing.py:1148` 获取账本锁，但锁内仍只使用调用方传入的旧 `block`；`drawing.py:1153`、`drawing.py:1155`、`drawing.py:1198` 都基于这个旧内存块复核和写入。
- 复现：先让 CLI/调用方读出已注册的 H1 block；在读盘后、获得账本锁前把 `drawings/<id>.md` 改一个字节为 H2；继续调用 `close_drawing(old_block, ...)`。事件校验仍看到 H1，`_registered_block` 也匹配 H1，最终可能写入带 H1 的 `drawing.closed`，而磁盘正本已经是 H2。
- C-27 只测试“先改盘、再启动 close CLI”，无法覆盖该竞态。
- 当前工作区还存在大量写集外修改、删除和未跟踪文件，因此无法证明“写集外一字未动”；这些修改不能仅凭当前状态归因给 T14。

**P0**
- 无。

**P1**
- `src/codist/drawing.py:1148`、`src/codist/drawing.py:1153`、`src/codist/drawing.py:1198`：关图锁内复核使用旧内存 block，存在磁盘制品与关图事件哈希不一致的 TOCTOU 漏洞。复现见第 7 项。修复：锁内按 `root/drawing_id` 重新读取并解析正本，重新计算 hash，与调用方 block、最新注册事件和裁决 artifact 全部比较后再 append。
- `tests/test_m10_adjudication.py:251`、`tests/test_m10_adjudication.py:297`、`tests/test_m10_adjudication.py:323`、`tests/test_m10_adjudication.py:362`：C-26/C-27 使用不同隔离 root，且债务只直接调用私有 `_disposition`，未覆盖同一账本上的完整债务对账入口。修复：每个用例使用一个 root、同一 artifact/event chain，注册、关图、closure check/confirm、`closure_debt.check`/CLI 全部串联；私有 helper 断言只能作为补充。
- `src/codist/supervisor_brief.py:196`、`src/codist/supervisor_brief.py:217`：`rubric_calibrations` 被提取但未被 `render_brief` 明确消费，review_wrong 校准在操作员简报中不可辨识。修复：将 calibration 转成确定性、带 seq/code/artifact 的简报条目，并保持其不生成 gate todo、不解除阻断、不升级。

**P2**
- `src/codist/gate_adjudication.py:1`：当前 378 行，超过 investigation 中“目标 360 行”，但低于 prompt 规定的硬上限 400 行；属于架构额度偏离，暂不单独构成阻断。可在修复 P1 时压缩重复校验或拆出非核心展示投影，但不得削弱纯函数边界。