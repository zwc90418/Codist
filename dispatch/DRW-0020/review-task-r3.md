# DRW-0020 rev1 自评审题目（r3：r2 之后的改动，请给终审）

只读评审。**不改文件、不跑测试套件**。允许读文件、`py -m codist.drawing check drawings/DRW-0020.md --stage list --json`、
`py -m codist.arch check arch/ARCH-0001.md`、`git status`。

## r2 的 findings 与本次改动（逐条核对文件实际内容，别信转述）

1. **[P0] W-01/W-07“两种输入仍是同一种”** → §4.4 换成一张**边 × 两条输入**的对照表：
   每条边一条**业务**负例（AC 的 case 方法，断言 `E_WORKER_TYPE_UNKNOWN` / `E_WORKER_KIND_MISMATCH` /
   `BLOCK_ROUTE_MISMATCH` / `E_DISPATCH_NO_STAGE` / `E_DISPATCH_MULTI_ARTIFACT` 等业务码）与一条
   **形状**负例（`worker_type` 不是字符串、`artifacts` 不是列表、`stage` 不在闭集、`ended` 缺必填键、
   `config_digest` 不是字符串……），两条输入不同、两条断言各自独立，wiring 的 `negative.cmd` 只绑形状那条的
   已登记码。`§4.4` 末尾删掉了“登记后 rev2 自动收紧”的承诺，改成“要改 `code_registry` 的登记口径
   （经审批的 schema 变更），本图不承诺”。
2. **[P1] 跨图依赖只在正文 / 能力表归属不一致 / Events 与 Budget 顺序相反** →
   §5.2 重写成四行（`ledger_shapes` 的 requested 可选字段→**T01**；`ledger_core`+`ledger_shapes` 的
   started/deferred/事件闭集/ended 前置/roles→**T03**；`dispatch.py` 的 `parse_spec`+`once`（写 started、
   ended、接预算）+发起者判定→**T02**；`doctor.py` 漂移接线→**T01**），每行带验收命令；明确
   **不写跨图 `depends_on`**（这是本图自己施工的改动，不是等别人交付），只留“原属主 + 前后 sha256”；
   删掉“或由原图重开再改”的第二条路。T03 的步骤顺序改成 C-02 `Events` → C-03 `Budget`。
3. **[P1] `ledger_shapes` 漏 `dispatch.requested` 的可选字段** → 新增 T01/D-05 专管 requested 的
   `worker_type` / `artifact_kind` / `stage` / `worker_md` / `config_digest`；T03/D-05 只追加
   started/deferred 与 ended 的 review/receipt 引用，并写明“requested 由 T01 落下”。
4. **[P1] `dispatch.once` 没安排写 started / 接预算** → T02/D-04 明确 `once` 在 runner **之前**写
   started、之后写 ended 并接单轮预算（超时 outcome=timeout）、发起者非督导即拒；T03 的 `Events`
   类用**真实 `once` + 假 runner + 注入时钟**验收“runner 回调里读得到 started、结束后三事件同 id、
   耗时 = started→ended”，`done_when.fail` 也把“只用人工构造事件”列为不算完成。
5. **[P1] “无收据不得提交”“缺锚点候选判定的讨论提交被拒”没有提交消费者** → 新增 **§5.3**：
   提交入口归 DRW-0021 的 `submit`，本图只交付两个可被调用的拒绝面（`worker_receipt#check_receipt`
   对空/坏收据拒绝；`worker_runtime#require_role` 拒 coverage 最终判定、允许锚点候选判定），
   并写明“提交入口真的调用了它们”由 DRW-0021 的 Submit 类证明；本图不声称提交门通过。
   T04/C-02 与 T05/C-02 的 `expect` 已改成这个口径。
6. **[P1] T06/C-09 的 Docs 类没有实施归属** → T06/D-02 改成“本任务**新增** Docs 类（它自己的交付物，
   实现与断言都归 T06），不改前五个任务的断言”；C-08 只跑八个业务类、C-09 只跑 Docs。
7. **[P2] §4.4 码表债** → 见第 1 条末尾：不再承诺“登记即可用”，写明需要改登记口径且本图不承诺。

## 另一个变化：上游 pin 在本轮中途换了

派工给的是 PRD rev32 / ARCH rev18；施工期间（`arch.registered` seq245，2026-11-16T02:41:56+08:00）
另一路把 PRD 升到 **rev33**、ARCH 升到 **rev19**，旧 pin 被 `E_ARCH_STALE` 判红。换 pin 前核对：
`prd/PRD-0001.rev32.json` 与 `rev33.json` 的 `requirements` / `acceptance` **逐条相同**（152 REQ /
178 AC，只差 `revision` 与 `confirmation`）；ARCH rev19 标题自述“组件、模块、层、ADR 与 rev18 逐字相同”。
正文 §2 记了这件事与理由。**请判断这个换 pin 是否可接受**（不是让你决定要不要换，而是判它有没有
偷偷改变本图的判据）。

## 请回答

1. r2 的 1 个 P0 与 6 个 P1/P2 是否真的修完？有没有哪条只是改了文字、合同没变？
2. 现在 `check --stage list --json` 的 10 条 block（`E_IMPACT_HOLD` 1、`E_DECISION_INCOMPLETE` 1、
   `E_DECISION_MISSING` 7、`E_PLACEHOLDER_MISSING` 1）是否**全部**来自本图无权写的目录？
3. 新增的 `Events`（含真实 once 路径）与 `Docs` 两个类、以及五条形状负例，是否让判据更强？
   有没有新的假绿？
4. `traces` / `deliverables.req_refs` / `scope` / `handover` / `authority_of` 是否仍然自洽？
5. 换 pin（rev33/rev19）有没有让任何一条判据偷偷改变含义？

## 输出

`[P?] <位置> — <问题> — <改法>`，最后一行 `VERDICT: pass` 或 `VERDICT: changes-requested`。
只报还能改在图纸里的问题；不要重报那 10 条外部门禁。
