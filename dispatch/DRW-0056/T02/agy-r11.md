已完成 **DRW-0056/T02 修复 R30（单读快照管线与 `review_store` 最小接口）**，完整收据已写入 [report-r30.md](file:///F:/codist/dispatch/DRW-0056/T02/report-r30.md)。

### 结论与行数预算

| 文件 | 行数 | 预算 | 净变化 |
|---|---:|---:|---:|
| [review_store.py](file:///F:/codist/src/codist/review_store.py) | 1202 | ≤ 1293 | -91 |
| [review_checks.py](file:///F:/codist/src/codist/review_checks.py) | 1933 | ≤ 1937 | +16 |
| [doc_review.py](file:///F:/codist/src/codist/doc_review.py) | 495 | ≤ 500 | +18 |
| [test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py) | 5854 | 测试文件 | +406 |

- 写集严格限定在上述文件与 [report-r30.md](file:///F:/codist/dispatch/DRW-0056/T02/report-r30.md)；未 commit，未改图纸/账本/ARCH/`reviews/`，未自发评审。

### 核心改动

1. **`review_store.py` 最小接口与去重**：新增 `verify_registered_bytes` 与 `read_registered_bytes`，合并原 L366–501 与 L733–814 重复内容校验且不放宽任何规则；`read_registered` / `registered_content_hash` 保持 100% 向后兼容，`registered_upstream_pins` 改走单读接口。
2. **`review_checks.py` 单读快照管线**：新增冻结 `VerifiedSnapshot`、操作级 `_SnapStore` 与唯一读入口 `load_snapshot`；展示、归属、切片、摘要、pin 展开、机器事实全部从同一快照派生，同身份冲突绑定报 `E_REVIEW_RECORD_STALE`。
   - `document_receipt_inputs` 先核验前驱节点再定 `baseline_block` 与三态分流，缺本地归档时安全复用已验前驱节点，否则归 `missing`；无受信 raw SHA 的历史图纸归档绝不索引未验字节。
   - `_hops_preserve_item` 拆为预备与核验两步，只消费已备节点。
   - 历史 `current` 与 `inherited` 边均先验宿主 `trusted_exec_sha256` 再按 `exec.delta_policy` 分流，节点记录 `origin_by_pair` 供本轮 S4 从真实作答祖先复核；`.raw` 单读并严格区分缺失（`missing_snapshot`）与篡改（`stale`）。
3. **`doc_review.py` 入口门禁与计划校验**：入口 `ok=False`（含缺 `artifact` 早失败）直接零派题、零传输、零 `ASSIGNED_KEYS`；delta 模式下冻结计划冲突独立于 `inherited` 数量，仅报 `/input/shard_plan`。
4. **S4 判据**：与 [approval-s4.md](file:///F:/codist/dispatch/M10/approval-s4.md) 改判表完全保持一致。

### 验证收据

- `tests.test_doc_review_run`：**23/23 通过**（原 19 项 + 新增单读计数/pin 替换、入口零传输/空继承计划冲突、历史 `current`/`inherited` 两策略正负例、前驱复用与 P3 负例收据）。
- 6 组关联回归（`test_review_channel`、`test_review_run_path`、`test_milestones`、`test_review_model`、`test_milestones_confirm`、`test_m6_review`）：**159/159 通过**。
- `git diff --check`：退出码 **0**。
