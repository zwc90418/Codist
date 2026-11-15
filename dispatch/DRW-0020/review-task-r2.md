# DRW-0020 rev1 自评审题目（r2：r1 之后改了什么，请复核）

你是只读评审者。**不要修改任何文件，不要跑完整测试套件。** 允许：读文件、
`py -m codist.drawing check drawings/DRW-0020.md --stage list --json`、`py -m codist.arch check arch/ARCH-0001.md`、
`py -m codist.drawing audit drawings/DRW-0020.md --json`、`git status`。

被评对象与上游事实同 r1（`drawings/DRW-0020.md` rev1；PRD-0001 rev32 的 REQ-140/141/146/147/148/149/151
与 AC-165/166/171/172/173/174/176；ARCH-0001 rev18 的 §2.3/§7.1/§9.1/ADR-017；`docs/DRAWING-CODES.md`；
`reqdiscuss/codist/2026-11-15-m7-worker.md` 的 #03/#04/#09/#10/#11/#12/#15）。出图记录见
`dispatch/DRW-0020/dry-run.md`，机器块由 `dispatch/DRW-0020/run/build_drawing.py` 生成（同一份内容）。

## r1 的 findings 与本次改动（请逐条核对是否真的改到了）

- **r1 P0｜W-04 把“不追溯”写成拒绝旧派发** → W-04 的负例改成**本次派发自己**的 md 哈希绑定被篡改
  （`PromptDocs.test_md_hash_binding_tampered`，已登记码 `E_FIELD_OUT_OF_RANGE`）；AC-172/c2 的
  “md 改一行旧派发不追溯”仍由 `PromptDocs.test_c2` 断言，T01/C-03 的 `expect` 与 `done_when.fail`
  都补了“不许拿当前 md 重算历史派发”。
- **r1 P0｜为过码表校验改写了上游错误合同** → 正文 §4.4 重写：AC-166 的
  `BLOCK_ROUTE_MISMATCH` / `E_DISPATCH_NO_STAGE` / `E_DISPATCH_MULTI_ARTIFACT` 与 AC-165 的
  `E_WORKER_TYPE_UNKNOWN` / `E_WORKER_KIND_MISMATCH` **一字不改**，由 `Stage.test_c1/c2/c3` 与
  `Types.test_c1/c2` 断言；每条 wiring **另配**一条形状错误负例（`test_stage_not_string_rejected`、
  `test_stage_blank_rejected`、`test_artifacts_over_limit`、`test_receipt_unknown_key_rejected` 等），
  `negative.error_code` 绑这些形状错误真实返回的**已登记**码。码表债写明 owner=supervisor、
  due=M7 收口前，并说明登记后 rev2 才收紧。
- **r1 P0｜跨图改动没有可执行依赖、且漏掉真实派发入口** → 正文 §5.2 改成四行表：落点文件 / 原属主 /
  **本图施工任务** / **验收命令**，分别是 T03（`src/codist/ledger_core.py` + `ledger_shapes.py`，
  验收 `tests.test_worker_contract.Events`）、T02（`src/codist/dispatch.py` 的 `parse_spec`/`once`，
  验收 `Stage`）、T01（`src/codist/doctor.py` 的漂移接线，验收 `Types`）、T02（派发发起者能力判定，
  验收 `Stage`）；四个文件都作为交付物列出（`infrastructure` 归宿，写清原属主与前后 `sha256`），
  并给了跨图 `depends_on`（`DRW-0016/T03`、`DRW-0016/T12`、`DRW-0019/T03`）的写法与“只消费未改”的替代路径。
- **r1 P0｜T02 把禁令扩到 `dispatch.requested`** → `must_not` 与 `done_when.fail` 改成只禁
  “写 `dispatch.started`、启动 runner、消耗预算”，并明写 `dispatch.requested` 可以留在账本里。
- **r1 P1｜REQ-141 的 operator 拒绝、REQ-149 的锚点/coverage 无执行断言** → operator 拒绝进
  `Stage`（`expect` 里点明“不是 AC-166 的 case”，不伪造 case 号）；锚点候选判定与 coverage 归属进
  `Authority`（`D-02` 的形状与 `C-02` 的 `expect` 都写了这两条非 case 断言）。
- **r1 P1｜T06/C-09 的命令证明不了文档结论** → 新增 `tests.test_worker_contract.Docs` 类，C-09 跑它：
  检查 `docs/WORKER.md` 的七节标题与每节一条 `{python}` 命令、`cross-drawing.md` 的四行各有属主与验收命令；
  教学**内容**质量在 `done_when.fail` 里明写“Docs 类不代替评审”。
- **r1 P2｜C-08 整文件会带进 DRW-0021 的类** → C-08 改成**显式列出本图八个类**的 unittest 命令
  （`Types / PromptDocs / Stage / Budget / Events / Receipt / Authority / SelfReview`）。
- **r1 P1/P2｜dry-run.md 占了干跑验收路径、并把外部门禁说成与内容无关** → `dry-run.md` 重写：
  明写“不是 REQ-44/REQ-144 的真实干跑”，把真实干跑列为**未完成的外部前置**；外部门禁改成带适用条件的
  说法（占位按本图 `(id,rev,hash)`、影响面按图与 pin 的对判、PRD 评审门有已注册/历史覆盖的跳过条件），
  并给本机实测退出码（full=2、list=2、arch=0、doctor=0）。

## 仍待你判断的

`check --stage list --json` 现在给 **10 条** block：`E_IMPACT_HOLD` 1、`E_DECISION_INCOMPLETE` 1、
`E_DECISION_MISSING` 7、`E_PLACEHOLDER_MISSING` 1。请自己数，并回答：

1. 这 10 条是否**全部**来自本图无权写的目录（`arch/impacts`、`arch/grants`、`reviews/`）？
   有没有一条其实是图纸内容问题、只是被归因掩盖了？
2. r1 五条 P0 是否真的修完（逐条对照上面的改动列表与文件实际内容，别信我的转述）？
3. 新增的 `Events` / `Docs` 两个类与五条形状负例，是否让“判据能红能绿”更强而不是更弱？
   有没有新的假绿（例如某条绿步在实现缺失时也会退 0）？
4. `traces` / `deliverables.req_refs` / `scope` 三者是否仍然自洽（改过 T01/T02/T03/T05/T06 之后）？
5. §5.2 的四处跨图改动：任务、交付物、验收命令、`depends_on` 写法是否真的可执行？
   有没有把“原属主”当成“不用验收”？
6. 与 PRD rev32 / ARCH rev18 是否还有口径冲突（尤其 §4.4 的“业务码 ≠ negative.error_code”论证）？

## 输出格式

`[P?] <位置> — <问题> — <可执行的改法>`，P0/P1/P2/P3 分级；最后一行 `VERDICT: pass` 或
`VERDICT: changes-requested`。只报还能改在图纸里的问题；**不要**再报那 10 条外部门禁（除非你发现归因错了）。
