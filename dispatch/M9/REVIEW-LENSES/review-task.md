# 代码评审任务：REVIEW-LENSES（修好代码评审通道只读取答与回退）

你正在对仓库 `F:\codist` 中当前工作区的未提交改动做只读独立代码评审。
**只读要求**：不得修改任何文件，不得运行测试套件（会挂死），只阅读源码与 `git diff` / 任务合同后给出结构化评审结论。

## 请阅读的文件

1. 任务合同：`dispatch/M9/REVIEW-LENSES/prompt.md`
2. 修改的源码：
   - `src/codist/channel_adapter.py`（当前 361 行，上限 400 行）
   - `src/codist/review_channel.py`（当前 1374 行，`arch/ratchet.json` 上限 1415 行）
   - `tests/test_review_channel.py`（新增 `ReadonlyReviewOnce` 测试类）
3. 关联只读参考：
   - `src/codist/review_lenses.py`
   - `src/codist/review.py`（`_run_report` 调用 `review_channel.review_once`）
   - `src/codist/review_report.py`（`verify_run_evidence` 核对 `probe` 与 `reviewer.channel`）
   - `tests/test_review_lenses.py`（`test_baseline_rejects_each_missing_lens`）
   - `reviews/CHANNEL-PROBE.json`（C-01 实测产物）
4. `git diff -- src/ tests/`（可只读查看）

## 评审维度（请严格审查并按 P0 / P1 / P2 / P3 分级）

1. **业务判据（4 条）**：
   - 判据 1：`read_only=True` 时不再要求评审者写盘；codex 取 `--output-last-message` 或 stdout 最后消息；agy 取终端响应文本；`lens-answer.json` 保留但不是唯一来源且优先级在通道输出之后。
   - 判据 2：从文本中解析 `biz`/`break`/`arch` 三栏；解析失败给出可定位错误（哪一路、来源、字节数、失败原因、输出预览），不再只报一句 `/lenses`。
   - 判据 3：一号通道失败（非 0 退出、超时、`receipt_unverifiable`、解析不出三栏）时回退到 `priority=2`（并验证回退组同样满足只读凭据），把回退写进返回值/报告与日志，同时保持 `probe_result` 与 `proof` 一致使 `codist.review check` 通过；全部通道失败才报错并列出每路原因。
   - 判据 4：复现命令 `CHANNEL-PROBE` 退出 0 且 `reviews/CHANNEL-PROBE.json` 含三栏与 findings。
2. **破环与边界**：
   - 符号链接、超大输出（> `MAX_ANSWER_BYTES`）、`NaN`/`Infinity`、恶意大量 `{` 导致 CPU 爆炸（R21）、`request_hash` 绑定、`fallback` 记录导致报告膨胀超过 64 KB。
   - 既有契约：`test_review_lenses.py` 的 `calls=1`、行 0 含 `lens-answer.json`、含 `不得运行测试命令`、`reviewer.channel` 无回退时不加多余字段；legacy `kind=="fixture"` 兼容分支是否合理、有无漏网风险。
   - 禁改集与硬约束：不弱化 `read_only=True`、不写死 provider/model/effort、不把三栏结果塞进账本或图纸。
   - `review_channel.py` 为守 1415 行棘轮所做的格式紧凑化有无引入任何行为回归或逻辑改动。
3. **架构纪律（M1 + R1–R22）**：
   - `channel_adapter.py` 与 `review_channel.py` 的职责划分（R3）、依赖方向（R2）、错误分类（R6）、资源上限（R21）、确定性（R22）。

## 输出格式

请按以下结构输出：
- 结论摘要（含 `P0: N / P1: N / P2: N / P3: N`）
- 逐条 finding（每条标明级别、文件:行号、问题、影响与修复建议；无则明确写无）
- 对 4 条判据与边界条件的逐项核对结论
