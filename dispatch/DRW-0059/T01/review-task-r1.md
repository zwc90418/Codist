# 代码评审：DRW-0059 / T01「宿主确定性生成受审清单」（Round 1）

你是独立只读代码评审者（`gpt-6.2-astra`，read-only 沙盒，**不要运行测试套件或写盘**，只读代码、图纸、PRD 与测试并输出评审结论）。

## 评审对象（本任务唯一写集）

1. `src/codist/supervisor_bundle.py`（新建，396 行，service 层，硬顶 400）
2. `src/codist/supervisor_wake.py`（修改，400 → 400 行，净增 0，仅在第 10 行 import 与第 393 行 `start_dispatch` 薄挂接 `supervisor_bundle.wrap_execute`）
3. `tests/test_supervisor_bundle.py`（新建，离线测试，类 `BundleProducer`，三方法覆盖 AC-229 c1/c2/c3）

## 权威对照文件（只读）

- `drawings/DRW-0059.md`（T01 块：D-01…D-03、C-01…C-03、`must_not`、`done_when`）
- `prd/PRD-0001.md`（`REQ-203`、`AC-229` 原文）
- `src/codist/code_bundle.py`（未改动，复用 `build_bundle` / `verify_bundle` / `task_path`）
- `src/codist/review_channel.py`（未改动，只读对照 `HostReview._process_request` / `_run_review`）
- `src/codist/worker.py`（未改动）
- `arch/ARCH-0001.md`（rev68：`supervisor_bundle` 为 `component=supervisor, layer=service`）

## 重点审查清单

请严格按 P0 / P1 / P2 / P3 逐条核查以下维度（只基于观察到的代码事实，指出具体 `file:line`）：

1. **REQ-203 / AC-229 业务与安全正确性**：
   - `changed` 是否严格只来自本轮基线（Git 工作树或隔离 FS 快照）与真实改动？是否绝对禁止用 `declared`/`writes` 冒充？零改动时是否硬拒而非回退？未声明改动是否原样留在 `changed` 与 `code_facts["undeclared"]`？
   - 请求准入（身份 `task`/`dispatch_id`/`run_id`、正整数 `round` 与文件名一致、不超 `max_self_review_rounds`、类型 `code`、重复/重放拒）是否严格先于建包与调用评审？
   - 确定性：是否存在隐式墙钟、不稳定排序、行尾或输入顺序漂移？同一已通过校验请求重放两次是否逐字节相同？
   - 原子发布 + 回读：`task.diff` 与 `code-bundle.json` 是否在非链接目录边界内用临时文件 + `fsync` + `os.replace` 原子发布并立即经 `code_bundle.verify_bundle` 回读？
   - 绕过风险：`supervisor_bundle._should_preserve_legacy_fixture` 与 `_install_host_review_hook` 是否存在被真实 worker 利用绕过宿主建包的风险或并发/多实例钩子隐患？
   - 缺清单与材料变更：材料或 `task.diff` 变化后旧清单/旧报告是否判 `E_REVIEW_RECORD_STALE`？缺清单是否报 `E_FIELD_MISSING` 且不退回裸文件（`E_FIELD_OUT_OF_RANGE`）？
2. **并行写集与行数硬约束**：
   - 是否遵守了不修改 `code_bundle.py` / `review*.py` / `closure*.py` / `drawing*.py` / `worker.py`？
   - `supervisor_wake.py`（400 行）与 `supervisor_bundle.py`（396 行）是否均 ≤ 400 行？
   - `supervisor_bundle` 作为 `service` 层是否违反层依赖方向或引入循环依赖？
3. **测试充分性与防假绿**：
   - `tests/test_supervisor_bundle.py` 的三个测试是否真正调用了真实的 `code_bundle.build_bundle` / `verify_bundle` / `review.main` / `submit` / `supervisor_wake.start_dispatch`（而非 mock 判定）？是否存在漏测的关键路径或断言空转？

## 输出格式要求

请直接给出：
1. 明确的 `verdict: pass` 或 `verdict: fail`（只要存在任何 P0/P1/P2 即为 `fail`）。
2. 逐级计数：`P0=N P1=N P2=N P3=N`。
3. 按严重度列出每条 finding（含 `id`、`severity`、`file:line`、问题与可执行修法）；若某级为 0 明确写 0。
