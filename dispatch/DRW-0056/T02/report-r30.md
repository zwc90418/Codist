STATUS: done

# DRW-0056/T02 修复收据（R30：单读快照管线与 review_store 最小接口）

## 1. 结论

已按 `dispatch/DRW-0056/T02/blocked-r29.md`、`dispatch/M10/investigation-0056-snapshot-pipeline-result.md`、`dispatch/DRW-0056/T02/astra-r28.md` 与 `dispatch/M10/approval-s4.md` 完成 R30 全部修复，落地单读快照管线与 `review_store` 最小字节校验接口：

- **写集与行数预算**：仅修改 `src/codist/review_store.py`（**1202** / ≤1293，净减 **91** 行）、`src/codist/review_checks.py`（**1933** / ≤1937）、`src/codist/doc_review.py`（**495** / ≤500）、`tests/test_doc_review_run.py`（5854 行），并落盘 `dispatch/DRW-0056/T02/report-r30.md`；未 commit，未改图纸/账本/PRD/ARCH/`reviews/`，未自发评审。
- **验证结果**：`tests.test_doc_review_run` **23/23** 全绿（原 19 项 + 4 项新增覆盖单读计数、pin 替换、stale 零派、前驱复用、历史两策略、空继承计划冲突），6 组关联回归 **159/159** 全绿，`git diff --check` 退出码 **0**。

## 2. `review_store.py` 最小接口与去重（净减 91 行）

- **`verify_registered_bytes(root, kind, artifact_id, revision, raw, *, path=None) -> str`**：复用唯一注册规则与已读缓冲区 `raw` 完成身份/内容哈希/归档规则校验，不再二次读盘。
- **`read_registered_bytes(root, kind, artifact_id, revision, *, verify_content=False) -> dict`**：单次读盘返回 `{label, path, sha256, bytes_len, raw[, content_hash]}`；`verify_content=True` 时对同一 `raw` 调 `verify_registered_bytes`。
- **重复校验合并与兼容**：合并原 L366–501 与 L733–814 两套内容校验至 `_verify_content_bytes` / `_verify_milestone_bytes` / `_verify_bytes_after_reg`，未放宽任何既有校验；`read_registered` 与 `registered_content_hash` 保持 100% 向后兼容，`registered_upstream_pins` 同步改为走 `read_registered_bytes` 单读。

## 3. 单读快照管线与 R28 逐条关闭清单

| 项目 | R28 / 调研问题 | R30 修法与落点 | 测试留痕（`tests/test_doc_review_run.py`） |
|---|---|---|---|
| **单读快照管线** | 同一已注册制品在展示、归属、切片、机器事实与校验中重复读盘；pin 中间态可被换包 | `review_checks.py` 新增冻结 `VerifiedSnapshot`、操作级 `_SnapStore` 与唯一读入口 `load_snapshot(root, ref, binding=None, *, store=None)`；展示（`_upstream_material_excerpts`）、归属（`_norm_evidence`）、切片（`_replay_upstream_lines`）、摘要、pin 展开（`_verified_pin_map` / `_resolve_cross_drawing_pins` / `_historical_cross_pins`）、机器事实（`_facts_valid` / `_milestone_delta_facts` / `document_receipt_inputs`）全部从同一快照派生；同身份冲突绑定直接报 `E_REVIEW_RECORD_STALE`。 | `test_pin_snapshot_read_once`（`Path.read_bytes` 计数断言生产与独立重放单读、pin 替换探针、冲突绑定 `stale`、新旧 `review_store` 接口兼容） |
| **图纸归档可信边界** | 无哈希记录的历史图纸归档原文未受 raw SHA 保护，却可能被当原文建立区间索引 | `load_snapshot` 对无受信 raw SHA 的历史图纸归档仅提供经 `drawing_hash` 校验的规范 `block` 供比对，置 `raw_trusted=False` / `tinfo=None`（绝不索引未验字节，回落 `delta_missing[prior_evidence_unverifiable]`）；一旦已验前驱节点提供受信 raw SHA，磁盘等价换写法归档与受信 SHA 冲突即判 `stale` 零派发。 | `test_delta_drawing_projection_is_not_source`（含无受信 SHA 回落 `prior_evidence_unverifiable`、有受信 SHA 冲突判 `stale` 零派发） |
| **前驱定性与复用** | `baseline_block is None` 时未复用已验前驱节点，或前驱核验晚于基准块解析 | `document_receipt_inputs` 先核验前驱节点，再定 `baseline_block` 与三态分流；当本地归档缺失且 `max(previous_revisions)` 已有无冲突的已验节点时，直接复用该节点的 `block`/`pins`/`digests`/`tinfo`（里程碑同步走 `milestones.plan_document`）；无可用前驱则归 `missing`。 | `test_delta_drawing_projection_is_not_source`（删归档 + 有效 `d1_res` 复用前驱继承 `T01`、派审 `T02` 并重放通过；删归档 + 无前报 `delta_current=[]` 零派发） |
| **逐跳已备节点** | `_hops_preserve_item` 运行期按路径再取文件 | 拆分为 `_prepare_hop_nodes`（预备节点序列）与 `_hops_preserve_item(root, kind, nodes, ..., s4=...)`（只吃已备节点，不按路径补读文件）。 | `test_delta_object_chain_gap_precedes_later_difference`、`test_pin_snapshot_read_once` |
| **入口 `ok=False` 零派发** | `run_document_review` 入口 `ok=False`（含缺 `artifact` 早失败或非法 pin 伴随变化项）仍进执行器或抛 `KeyError` | `doc_review.py` 新增 `_early_input_failure` 与统一入口门 `skip_exec`；先判 `receipt_inputs.get("ok") is False`，早失败缺字段安全返回本地失败结果；任何 `ok=False` / 前驱失败 / 计划冲突路径均跳过 `_execute_shards`，零传输调用、零尝试、零 `ASSIGNED_KEYS`。 | `test_invalid_inputs_make_zero_transport_calls`（非法 pin `2.0` + 改动 `T02`、缺 `artifact` 早失败，传输桩断言调用 0 次、尝试 0、无 `ASSIGNED_KEYS`） |
| **计划冲突独立于继承数** | `inherited` 为空时预算/计划冲突未拦截，或附带多余 `/coverage/...` finding | `doc_review.py` 新增 `_plan_matches`：delta 模式下不论 `inherited` 是否为空均校验冻结 `shard_plan`（含 `body_shards`/`pair_shard`）与同一快照一致，冲突仅报 `/input/shard_plan` 一条 finding 且零派发（baseline 模式保持预算覆盖兼容）。 | `test_invalid_inputs_make_zero_transport_calls`、`test_delta_object_equivalence_is_budget_independent`（空继承与非空继承计划冲突均精确断言 `["/input/shard_plan"]` 且零派发） |
| **历史 `delta_policy` 双正例** | 历史旧策略仅兼容 `current`，未对历史 `inherited` 边按 `exec.delta_policy` 分流；多跳 `origin_rev` 追溯易误杀 | 先验宿主 `trusted_exec_sha256` 再读 `exec.delta_policy`；`is_s4` 同时控制历史 `current`（`hist_dis_cur`）与历史 `inherited` 边（`_verify_edge` → `_hops_preserve_item(..., s4=is_s4)`）；`verify_document_receipt` 兼容真实 `93d35d70` 旧收据格式；节点记录 `origin_by_pair`，本轮 S4 从真实作答祖先 `origin_rev` 起逐跳复核（保住 `prior_chain_changed_intermediate` 又不误杀合法旧包）。 | `test_legacy_current_receipt_replays`（真实 `93d35d70` 旧 `current` 正例 + S4/未知策略/坏哈希三负例）、`test_legacy_inherited_receipt_replays`（`93d35d70` 与 Format-A 旧 `inherited` 正例 + S4 rev3 留守/回退均保 `prior_chain_changed_intermediate` + 无变化继承 + S4 负对照） |
| **P2-1 `.raw` 单读与显式 raw** | `_verify_prior_node` 与独立重放可能对 `.raw` 重复读盘或混淆缺文件与篡改 | `_verify_prior_node` 对 `snapshot["path"]` 单次读入（无论 `raw=None` 或显式 `prior_artifact_raw`），区分缺文件（`missing_snapshot=True` → 逐项 `prior_evidence_unverifiable`）与字节不符（`E_REVIEW_RECORD_STALE` 零派发），并将已验 `rec_raw`/`exec_raw`/`verified_raw` 与 `_snap_store` 传入 `verify_document_receipt`。 | `test_delta_confirmed_milestone_round_trip`（补齐显式 `prior_artifact_raw` 缺文件 vs 篡改对照；`test_pin_snapshot_read_once` 计数单读） |
| **P3 负例收据补全** | 部分负例未锁死缺键、错误码与路径 | `test_delta_object_chain_gap_precedes_later_difference` 补齐 `aver3_bad`、`aver3_m` 的缺键、code 与 path 断言。 | `test_delta_object_chain_gap_precedes_later_difference` |

## 4. S4 判据与 `approval-s4.md` 改判保留对照表

| 类别 | 场景 / 夹具 | S4 现判据 | 状态 |
|---|---|---|---|
| **改判重审** | `prefixABC → prefix\u0041BC`（引文外转义双向）、`😀 ↔ \ud83d\ude00`（代理对双向）、宽引文跨字段、同对象无关成员、上游关联 AC/术语原文转义 | `delta_current` / `changed` | 保留未删 |
| **改判重审 / 链缺口** | `prior_chain` 数组重数变化、三代经转义再保持/恢复（含中间层为旧策略 `inherited` 收据） | 直接变化 `delta_current`；三代中间变化 `prior_chain_changed_intermediate` | 保留并补全旧包衔接 |
| **改判不可核** | 跨对象逗号、重复键/ID、散文区、无 `schema` 旧图纸投影、无受信 SHA 归档原文、缺 `.raw`、无前驱可复用时缺直接前驱 | `delta_missing[prior_evidence_unverifiable]`（零派发） | 保留未删 |
| **改判继承** | 仅改分片预算（含删计划重建）、上游选行排名位移、删归档但已验前驱节点可安全复用、旧策略历史 `current`/`inherited` 收据无变更衔接到本轮 S4 | `inherited`（不派发） | 保留并补全 |
| **严格阻断** | 冲突绑定 / 归档与受信 SHA 冲突 / 篡改 `.raw` / 非法 pin / 入口 `ok=False` / delta 冻结计划冲突（无论 `inherited` 是否为空） | `E_REVIEW_RECORD_STALE` 或 `/input/shard_plan`（零传输、零尝试、零 `ASSIGNED_KEYS`） | R30 全量收口 |

## 5. 文件行数与验证收据

| 文件 | 当前行数 | 预算上限 | 净变化 | 判定 |
|---|---:|---:|---:|---|
| `src/codist/review_store.py` | 1202 | ≤ 1293 | -91 | 通过 |
| `src/codist/review_checks.py` | 1933 | ≤ 1937 | +16 | 通过 |
| `src/codist/doc_review.py` | 495 | ≤ 500 | +18 | 通过 |
| `tests/test_doc_review_run.py` | 5854 | 测试文件 | +406 | 通过 |

| 检查项 | 命令 | 退出码 | 结果 |
|---|---|---:|---|
| 文档评审端到端套件（23 项 = 原 19 + R30 新增 4） | `$env:PYTHONPATH='src'; E:\python\python.exe -X utf8 -m unittest tests.test_doc_review_run -v` | `0` | `Ran 23 tests in 15.485s — OK` |
| 6 组关联回归套件（159 项） | `$env:PYTHONPATH='src'; E:\python\python.exe -X utf8 -m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm tests.test_m6_review` | `0` | `Ran 159 tests in 4.243s — OK` |
| 写集空白/格式检查 | `git diff --check` | `0` | 无输出（0 问题） |
