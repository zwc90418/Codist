# 只读代码自评审：DRW-0056 / T02（文档执行与逐项证据）

你是独立只读代码评审者。请对 `F:\codist` 工作区中 DRW-0056 / T02 的实现与测试做严格的静态代码与契约评审。

## 硬约束（必须遵守）

1. **只读**：严禁修改任何文件、账本、图纸、ARCH 或执行任何 Git 写操作。
2. **禁止运行测试套件**：严禁运行 `unittest` / `pytest` / `codist.arch` 或任何会启动子进程跑测试的命令（评审环境运行测试会挂死）。仅可读取文件与运行只读 `git diff` / `git status` 检查改动。
3. **只审 T02 范围**：不要求 T03（`review.py` CLI 分流与安全发布、消费门按受信生效点启用收据复核、退役旧只探针路径）的内容在 T02 出现；区分「T02 应解决的缺陷」与「明确归属 T03 的后续工作」。注意工作区中可能存在并行任务的未提交文件（如 `closure*`/`ledger_*`/`submit.py`/`supervisor_bundle.py`），不在 T02 写集内，请忽略。

## 必读材料

1. `drawings/DRW-0056.md`（T02 块：D-01…D-05、C-01…C-04、X-01…X-04、`done_when`、`must_not`、`declarations`、接线 W-04）
2. `prd/PRD-0001.md` 的 `REQ-208` / `AC-234` 原文
3. T02 写集产物（请结合 `git diff -- <file>` 对照既有实现）：
   - `src/codist/doc_review.py`（新建，387 行，硬顶 400）
   - `src/codist/review_model.py`（修改，616→605 行，净减 11，锚点 616）
   - `src/codist/milestones.py`（修改，948→934 行，净减 14，锚点 948）
   - `src/codist/review_checks.py`（修改，1817→1797 行，净减 20，锚点 1817）
   - `tests/test_doc_review_run.py`（修改，新增 C-01…C-04 四条用例）
4. 只读对照接缝：
   - `src/codist/review.py`（核对零改动，2090 行）
   - `src/codist/review_transport.py`（核对零改动，391 行）
   - `src/codist/review_rubric.py`、`src/codist/review_schema.py`、`src/codist/slice_digest.py`

## 现场已跑通的门禁摘要（供核对上下文，勿重跑）

- `tests.test_doc_review_run`（含 T01 4 条 + T02 C-01…C-04 4 条，共 8 条）→ 全部 OK，退出码 0
- `tests.test_review_channel tests.test_review_run_path tests.test_review_model tests.test_milestones tests.test_milestones_confirm tests.test_m6_review` → 159 tests OK，退出码 0
- `py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` → 退出码 0（`doc_review` 按 ARCH rev68 归 `service` 层，仅施工期 `W_ARCH_PLANNED_MATERIALIZED` 告警）
- `git diff --check -- src/codist/doc_review.py src/codist/review_model.py src/codist/milestones.py src/codist/review_checks.py tests/test_doc_review_run.py` → 退出码 0

## 评审维度

1. **候选身份、scope/pins 共用与依赖边界（D-02/D-03/D-05/W-04）**：
   - 候选字节是否单次读入并核对快照身份（`sha256`/`bytes_len`）？
   - 四类文档（`prd`/`arch`/`drawing`/`milestones`）的 `scope` 与 `pins` 是否与既有注册门一致？里程碑候选是否共用 `MILESTONES` + 下一版（`review_model.milestone_candidate` / `milestones.next_rev`），且不改已确认 `docs/plan.milestones.json` 旧报告回读？
   - `doc_review.py` 是否零反向导入 `review_checks`、零 `service -> cli` 依赖、无环？
   - `review_checks.document_receipt_inputs` 是否未提前启用 T03 新注册门？
2. **宿主本地逐项判答与覆盖投影（REQ-208 / AC-234/c1-c2）**：
   - 顶层四个 `coverage` 数组是否**仅投影**宿主验证通过的 `covered` 项，彻底忽略模型自报 `coverage`？
   - 未知键、重复键、漏答、伪造材料/越界行号/错引行号、快照哈希不匹配是否全部拒绝且不可放行？
   - 发现阻断 finding 时项仍可记 `covered` 但结论为 `fail` 且不声明独立性？
   - 是否复用既有 `review_rubric` 四类判定且不改 `review_rubric.py`？
3. **delta 继承与上游切片等价（AC-234/c3）**：
   - 是否仅在前报通过、独立、与自身快照字节匹配、执行收据与分片完整性验证通过、项与相关输入未变时才继承并保留 `inherited_from` 来源？
   - 篡改前报分片/快照、前报绑定错候选版/错身份（如 `PLAN` 冒充 `MILESTONES`）、改相关输入是否拒绝（`E_REVIEW_RECORD_STALE`）？
   - 新旧上游 pin 换版但消费切片经 `slice_digest.verify_upstream_pin` 验证等价时，是否不因仅换版而拒？
4. **真实收据、确定性分片、64 KB 上限与失败落点/切换接缝（AC-234/c4）**：
   - 每次真实尝试是否记录序号、通道、provider/model、request_hash、terminal、真实 exit_code（无退出码记 null 不补 0）、answer_sha256？
   - 超容量正文是否确定性无损分片（不截断冒充全量）？逐项证据是否分片，主报告仅绑定摘要与哈希且 ≤64 KB？
   - `verify_document_receipt` 能否从分片收据重建全量覆盖，且缺片/改哈希/截断正文分片清单时全部拒绝 `E_REVIEW_RECORD_STALE`？
   - 服务是否不发布正式报告、返回独立失败落点 `failure_path`/`failure_report`，并提供只接受宿主受信 `EffectivePolicy` 的切换接缝 `requires_doc_receipt`？
5. **边界/安全/行数/测试质量**：
   - 核查边界条件（如 `doc_review.py` 中 `shard_text`、`verify_document_receipt`、多 shard 下的 `rubric` / `findings` / `arch` 双线合并、非法输入、`prior_report` 校验绕过风险、跨图 pin、空 scope 等）是否存在 P0/P1/P2 缺陷。
   - 核对行数预算：`doc_review.py` ≤400、`review_model.py` ≤616、`milestones.py` ≤948、`review_checks.py` ≤1817、`review.py` 0 改动。

## 输出格式要求

请严格包含以下结构：
1. 首段给出明确结论行：`verdict: pass` 或 `verdict: fail`（存在任何 P0 或 P1 必须判 `fail`；若存在需修复的 P2 也请判 `fail`）。
2. 按 **P0 / P1 / P2 / P3** 分级逐条列出 finding，每条写明：`file:line`、问题事实与影响、最小修法（对应级别无问题写「无」）。
3. 逐条核对 C-01…C-04、D-01…D-05 与 `must_not` 的符合情况。
4. 末尾给出计数汇总行：`P0=<n>, P1=<n>, P2=<n>, P3=<n>` 以及 `verdict: pass` 或 `verdict: fail`。
