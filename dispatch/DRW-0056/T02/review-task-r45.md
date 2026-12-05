# DRW-0056/T02 · 终审（覆盖 R44 → R45 全量）

只读评审。不要修改文件、不要跑测试套件、不要写 Git、不要操作账本。允许 `git show` / 读任意文件。

## 对象

`git diff aae864a0..21bca2a0 -- src/codist tests`（R44 单一核算 + R46 三条 P1/一条 P2 + R45 第 3 步）。
当前工作树即该状态（HEAD `21bca2a0`）。

合同与依据：`drawings/DRW-0056.md` rev5 的 **T02** 段（尤其 rev5 那句“签发读取凭据的判定权收归
`doc_receipt_binding.py` 一处，`review_checks` 与 `doc_delta` 只适配事实与错误路径，**不得各自决定
『哪些事实必须取得』**”）、`prompt-repair-r43.md`、`investigation-r42-result.md` §3/§5、
`astra-r44.md`、`astra-r44f.md`、`investigation-r44e.md`、`report-r44.md`、`report-r45.md`。
证据：`run/r44/51`–`56`、`run/r46/01`–`06`、`run/r45/00`–`06`（48/66/93 OK、arch exit 0、空白 0）。

## 五组要验

**A. rev5 的那句约束是否真的成立。** 现在还有没有第二处决定“哪些上游/材料/pins 必须取得”？
（`document_receipt_inputs`、`_replay_upstream_lines`、`_verify_prior_node`、`doc_delta`、`doc_materials` 逐个看，
点名残留的重复派生，或明确说“没有了”。）

**B. R46 那四条是否仍然成立**（R45 动过同一批函数，可能把口子又打开）：
`upstream_lines` 严格递增正整数/与权威行精确比较、证据分片逐项校验、跨图 `StoreError` 统一转换、
`attempt_count == len(exits)`。用评审自己的反例复述，不要只读代码。

**C. R45 的迁移是否等价。** `_check_prior_inputs` 的三态映射有没有丢掉“真缺件可降级”的合法路径
（这是唯一允许降级的缺口）；`document_receipt_inputs` 的 pins 派生是否会在**合法**输入上误杀
（无上游 PRD、legal baseline ARCH、只有摘录、历史多代继承）；`doc_delta` 的权威行比较是否会把
“等价转义/换钉”判成变化。误杀按 P1 报。

**D. 预算是否靠删除达成、而不是压行。** `review_checks` 1814→1784（−30）、`doc_materials` 375→391、
`doc_facts` 391→396：新增的每一段是否都去了“该去的地方”（`doc_facts` 承接必需种类规则、
`doc_materials` 承接材料解析），有无一行多语句或删解释性注释。

**E. 判据一致性。** 48/66/93 的绿灯是否可能来自“断言跟着实现改”——尤其 R45 新增的那 1 条用例、
以及 `_check_prior_inputs` 三态映射处的断言；如果某条断言只是把旧写法换了个名字而语义变弱，按 P1 报。

## 输出

首行 `pass` 或 `fail`；随后 `P0 / P1 / P2` 清单，每条 `file:line` + 可触发的输入或路径 + 影响 + 建议修法；
最后给计数。只报你能在代码里定位的问题，不要复述已修好的项。
