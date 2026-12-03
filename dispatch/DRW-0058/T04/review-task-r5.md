# 五轮复审：DRW-0058 rev2 / T04「收口豁免输入清单、红证绑定与配对权威 repair」

你是独立只读评审者（`gpt-6.2-astra`，read-only，**不要运行测试套件、不要写盘**）。只读代码、图纸、前轮评审与测试。

## 权威与上轮基线

- `drawings/DRW-0058.md` 的 T04 块：D-15…D-31、C-09…C-11、`must_not`、`done_when`。
- `dispatch/DRW-0058/T04/astra-r4.md`：四轮结论为 **worker 写集内 `P0=0 P1=3 P2=5 P3=0`**（R3-01、F01、F07、F04、N01、R4-01、R4-02、R4-03）；**外部非写集 `P0=0 P1=0 P2=2 P3=0`**（仅 F08、X01）。
- 写集与行数上限见图纸 T04 `declarations`；`review*.py`、`worker.py`、`channel_adapter.py`、`process_tree.py`、`supervisor*.py`、`drawing*.py`（除授权 D-27 `drawing_checks.py`）、`arch/**`、`ledger/**`、`tests/test_m10_waiver.py` 禁改。

## 本轮已改范围（逐项关闭 R4 写集内全部 8 项）

1. **R3-01（P1）**：`gate_pairing_core._narrow_pytest_key` 扩展覆盖 pytest 全部常见展示/告警选项（`--disable-warnings`、`--disable-pytest-warnings`、`-l`/`--showlocals`、`--full-trace`、`-q+`/`-v+`、`--show-capture`、`--durations`、`--durations-min`、`--maxfail`、`-W`、`--code-highlight`、`--color`、`--capture`、`--tb`、`-r` 及其 `=` 形式），同时继续拒绝 `-k`/`-m`/`--ignore`/`-o`/`-c`/`-p` 等会改变选择或配置的选项。`tests/test_m10_gate_hardening.py` 对 `--disable-warnings` 的真通过与 skip（以及 `-rN` skip）分别走正式 `closure.confirm`，断言真通过落账、skip 退出 2 且零追加。
2. **F01（P1）**：`closure_red_receipt._verify_code_report` 引入 `review_schema`（service→domain 无环），直接调用 `review_schema.validate_report(dict(doc))` 核验完整正式 `codist/review@2` 报告合同，再核对本任务、派发与 bundle 绑定。`tests/test_m10_gate_consistency.py` 与 `tests/test_m10_gate_hardening.py` 正例均先断言 `review_schema.validate_report(rep_doc)[0] == []`，并新增只删必填 `conclusion` 且同步摘要的反例。
3. **F07（P1）**：`closure_red_receipt._checked_bundle_file` 按 `code_bundle._relative` 原始拼写做仓内安全解析（不经 `normalize_rel` `.strip()`），保留原拼写传入 `impl_mtimes` 并在 `verify_red_timing` 锁内用同一函数复核。`tests/test_m10_gate_consistency.py` 增补 `"impl/ sp.py"`（早于红输出）与 `"impl/sp.py"`（晚于红输出）共存的用例，断言采集与锁内复核均取 `"impl/ sp.py"` 并拒绝。
4. **F04（P2）**：`gate_pairing_core.runner_output_failed` 改从 pytest 终局最后一行非空输出识别统计行（`_PT_STAT_LINE_RE.fullmatch(last)`），剥离 `Captured` 输出段使捕获日志不参与任何统计或异常判定。`tests/test_m10_gate_hardening.py` 增补打印完整统计行 `1 passed in 0.01s` 的原生失败用例（`-q` 与 `-q -s` 均通过），保留终局混合结果拒绝断言。
5. **N01（P2）**：`tests/test_m10_gate_hardening.py` 用同一合法失败尾部填充 `b"#"` 构造恰好 **16 MiB（16,777,216 B）** 与 **16 MiB + 1 B（16,777,217 B）** 两份输出，保持同步摘要、相邻任务与 `_read_bounded_with_stat` 读取探针，证明仅大小边界决定 `(True, True)` vs `(False, True)`。
6. **R4-01（P2）**：`gate_pairing_core._clean_text` 在解析副本上去除 ANSI CSI 颜色序列（原始字节继续用于哈希），红/绿摘要正则均支持 `--color=yes`。`tests/test_m10_gate_hardening.py` 用同一 argv 覆盖 `--color=yes` 的真绿、真红与 skip。
7. **R4-02（P2）**：`closure_red_receipt._bundle_impl_mtimes` 保留 `files[]` 的 `(sha256, bytes_len)` 绑定，并以 64 KiB 分块流式核对任务 diff 的实盘 `(sha256, bytes_len)`。`tests/test_m10_gate_consistency.py` 在空 diff 正例上仅将 `bytes_len` 从 0 改为 1 并同步外层摘要，断言拒绝。
8. **R4-03（P2）**：`evidence_waiver.decide` 在集合查询前校验 `type(rerun.get("schema")) is not str`，避免 JSON 中 `schema: []` 抛 `TypeError`。`tests/test_m10_waiver_archive.py` 补坏类型返回 `E_LEDGER_SCHEMA` 的断言并保留合法 `@3`/`@4` 用例。

## 必须核查

1. 逐项核查 R4 写集内 8 项（R3-01、F01、F07、F04、N01、R4-01、R4-02、R4-03）是否全部彻底关闭，是否存在新回归。
2. 复核新增边 `closure_red_receipt`（service）→ `review_schema`（domain）是否符合 ARCH 层规则且无环。
3. 核查 17 个文件物理行数上限（`ledger_store` 422/423、`gate_pairing_core` 360/360、`closure_red_receipt` 239/240、`evidence_waiver` 300/310、`waiver_receipt_model` 189/189 净增 0、`test_m10_gate_consistency` 2147/2150、`test_m10_waiver_archive` 277/300、`test_m10_gate_hardening` 392/400）、写集边界与禁改约束。
4. 明确给出 **worker 写集内 P0/P1/P2/P3 计数** 与 **外部非写集前置项（F08、X01）计数**。

## 输出

1. 首行 `verdict: pass` 或 `verdict: fail`。
2. `P0=N P1=N P2=N P3=N`（分别标明 worker 写集内计数与外部非写集计数）。
3. Findings：`id | severity | file:line | 问题 | 可执行修法`。
4. R4 全部 10 项（8 写集内 + 2 外部）闭环状态表。
5. 静态不可证处明确写「静态不可证」。
