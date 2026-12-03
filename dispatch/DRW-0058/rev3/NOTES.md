# DRW-0058 rev3 候选札记

候选：`dispatch/DRW-0058/rev3/DRAW-0058.md`（`revision: 3`）。本会话**只写**候选与本札记；没有创建 `reviews/` 占位、没有改 `drawings/DRW-0058.md` / `drawings/REGISTRY.json` / `ledger/**` / `reviews/**` / `arch/**` / `src/**` / `tests/**`，没有 commit。

## 1. 校验结果

命令：

```text
python -X utf8 -m codist.drawing check dispatch/DRW-0058/rev3/DRAW-0058.md --root . --stage full
```

退出码：**2**。剩余两项均为注册前预期项：

```text
E_PLACEHOLDER_MISSING /: DRW-0058 rev3 既没有占位（DRW-0058.rev3.placeholder.json）也没有评审记录（DRW-0058.rev3.review.json）：注册前必须落一条
E_CONFIRMATION_MISSING /confirmation: 正式校验必须带 confirmation（operator 或 supervisor 代签）
```

没有创建 `reviews/DRW-0058.rev3.placeholder.json`，也没有伪造 confirmation；按任务要求只报告，不补占位、不登记。

`--stage list` 同样退出 2，只剩 `E_PLACEHOLDER_MISSING`（list 阶段不要求 confirmation）。

## 2. T03 改动点

- 任务标题改为“跨派发前报服务能力：选择器、可信派发输入与受理依据”，`kind` 仍为 `fix`。
- 步骤：`C-06`（冻结兼容行，原同名测试）、`C-07`（显式更早报告拒绝）、`C-08`（跳过中间轮次拒绝）、`C-20`（选择器自读已验证历史、拒绝 `events=` 注入）、`C-21`（可信派发输入：任务/受审束/pin/派发 ID/`prior` 五元组，三处 prompt 摘要一致，无前报显式 `prior=null`，事后补写拒绝）、`C-22`（受理依据携带预期前报与报告 SHA，锁内复核复用调用者已持锁历史）。
- 写集严格四个文件：`src/codist/cross_dispatch_prior.py`、`src/codist/dispatch.py`、`src/codist/submit.py`、`tests/test_m10_cross_dispatch.py`。
- `must_not` 保留宽族禁令：不得碰 `src/codist/review*.py`、`src/codist/supervisor_*.py`、`supervisor.py` 及 forbidden 中任何路径；并明确“不把 c1 记作 T03 已关闭”。
- `C-07/X-07`、`C-08/X-08` 原样保留；`C-06` 的 PRD 原命令与完整断言移到 T05。

## 3. T05 改动点

- 标题：“跨派发前报消费与两条落账入口接线”；`kind: fix`；`depends_on: ["T03","DRW-0056/T03","DRW-0059/T04"]`；`prerequisite` 只写本图可解析的 `task_accepted(T03)`（跨图依赖由 `depends_on` 表达）。
- 步骤四组：
  1. `C-06`：真实 `supervisor_wake.start_dispatch` + 真实 `HostReview` / `codist.review run`（只替换外部评审通道），D1/r2 finding 被 D2 实际承接，报告为 delta，D1 字节不变，`WakeService._advance` 落 `task.accepted`；轮号固定 D1/r2 → D2/r1 → D2/r2。
  2. `C-23`：`accept_code` 已返回后，经 `WakeService._advance` 与 `record_adjudication` 两条真实 append 路径发布/替换前报必须 stale，无新 `task.accepted`，含 pending journal 恢复与合法重放。
  3. `C-24`：两写者同/异摘要、选择后登记前插报告、发布后中断；C-07/C-08 回归；可信绑定却交 baseline 必拒。
  4. `C-25`：AC-228 三个原命令 + 评审桥/透镜/报告/督导唤醒/督导裁决/派发事件/既有提交回归（`unittest discover`）。
- 写集十个文件，与调查 §1/§6 一致：`review.py`、`review_lenses.py`、`review_model.py`、`review_channel.py`、`review_report.py`、`supervisor_wake.py`、`supervisor.py`、`cross_dispatch_prior.py`、`submit.py`、`tests/test_m10_cross_dispatch.py`。
- 机器块新增 `EP-12`–`EP-16`、`W-13`–`W-23`；`EP-06` 改为 T03 c2，`W-07/W-08` 改指 c2/c3，`W-09` 与 T04 定义未动。
- `T01/T02/T04` 机器定义逐字未改（用 Python 对比 rev2 验证）；`T03` 的 `traces` / `expected` / `done_when.evidence` 也逐字未改（见 §6）。
- 图级 `forbidden` 由宽 glob 改为逐文件枚举：仍禁止全部未放行的 `review*.py` / `supervisor_*.py`，只给 T05 十个精确文件让出写权；T01/T02/T04 的 `must_not` 原样保留宽族禁令，T03 继续显式禁止 `review*/supervisor_*`。

## 4. 行数预算（R2 实读 + 本会话复量）

| 文件 | 实测 | T03 目标 | T05 目标 | 性质 |
| --- | ---: | ---: | ---: | --- |
| `src/codist/cross_dispatch_prior.py` | 597 | ≤650（+53） | ≤720（+70） | 净增：可信输入、受理依据、原子发布、锁内复核 |
| `src/codist/dispatch.py` | 826 | ≤840（+14） | ≤850（+10） | 薄接入 |
| `src/codist/submit.py` | 782 | ≤800（+18） | ≤815（+15） | 净增：受理依据与锁内复核 |
| `src/codist/review.py` | 2090 | — | ≤2130（+40） | 净增：跨派发选择、轮号、首轮前报 |
| `src/codist/review_lenses.py` | 398 | — | ≤425（+27） | 净增：跨派发 prior 边 |
| `src/codist/review_model.py` | 616 | — | ≤645（+29） | 净增：跨派发轮号/模式 |
| `src/codist/review_channel.py` | 1373 | — | ≤1402（+29，仍 ≤ 棘轮锚 1402） | 薄接入 |
| `src/codist/review_report.py` | 399 | — | ≤420（+21） | 净增：跨派发链回验 |
| `src/codist/supervisor_wake.py` | 400 | — | ≤400（净增 ≤0） | 顶格，仅薄接入 |
| `src/codist/supervisor.py` | 400 | — | ≤400（净增 ≤0） | 顶格，仅薄接入 |
| `tests/test_m10_cross_dispatch.py` | 845 | ≤980（+135） | ≤1180（+200） | 净增测试 |

本图不新建模块。`cross_dispatch_prior.py`、`review_report.py`、`review_lenses.py` 已接近或超过 400 行，施工前需按既有流程办理 `ratchet.allocated`；`supervisor_wake.py` / `supervisor.py` 必须净增 ≤0。

## 5. T05 依赖理由

- `T03`：提供跨派发选择、可信派发输入构造、受理依据与锁内复核入口；T05 只消费这些服务能力，不重写选择规则。
- `DRW-0056/T03`：交付 code 评审的正式入口、消费端与失败落点（`review*.py` 的真实发布/注册边界）；T05 的首轮跨派发前报必须经该入口消费，才能证明“选择器选中”变成“评审实际使用”。
- `DRW-0059/T04`：交付宿主准入凭证与生产桥单次调用接缝；T05 的 `start_dispatch` 真实派发输入与 `record_adjudication` 落账复核要建立在该桥的准入/单次调用判据上。
- 三者任一未受理时 T05 不得开工；T05 未通过时 `AC-228/c1` 保持未满足。

## 6. 调查 §6 需要修正/说明的地方

1. **T03 的 `expected` / `done_when.evidence` 已被 REQ-34 冻结，不能删 C-06/X-06。** `drawing check` 对已 `task.activated` / `dispatch.requested` 的 T03 报 `E_REVISION_DROPS_ACCEPTED`：`expected` 与 `done_when.evidence` 必须与 rev2 逐字相同。候选因此**保留** `X-06/X-07/X-08` 与 `C-06/C-07/C-08`，把 `C-06` 标为“冻结兼容行”，只复跑同名测试，不承担 c1 的最终验收；c1 的最终验收与真实接线由 T05 的 `C-06/X-06` 给出。新增的 `C-20/C-21/C-22` 作为步骤执行，但因字段冻结不新增 `expected` 行。若必须从 T03 彻底删除 C-06/X-06，需要操作员对 REQ-34 冻结的显式授权/新任务载体，不能用升 revision 绕过。
2. **`architecture.modules` 不能重复声明他图属主。** `review_model` 属 `DRW-0016`、`review_report` 属 `DRW-0024`；`cross_dispatch_prior` 在本图内同时被 T03/T05 写，模块属主会冲突。候选只把 `review`、`review_lenses`、`review_channel`、`supervisor_wake`、`supervisor` 作为接线节点声明；T05 仍按写集修改 `review_model.py`、`review_report.py`、`cross_dispatch_prior.py`，交付物/写集里逐条列出，不靠 `architecture.modules` 冒充属主。
3. **跨图依赖只能写 `depends_on`。** `prerequisite` 的 `task_accepted(...)` 只接受本图 task_id；`task_accepted(DRW-0056/T03)` 会被 `E_PREREQUISITE_UNKNOWN` 拒绝。已改为 `depends_on` 三图 + `prerequisite` 仅 `task_accepted(T03)`。
4. **wiring 的 `negative.cmd` 不能引用尚未存在的新测试方法。** 新测试方法在候选阶段没有落盘，`tests.test_...test_new` 会触发 `E_CREATED_COVERAGE` / AST 方法不存在；用 `-k` 过滤器又会被 `gate_pairing` 当作宽套件/过滤器负例（W-08 型号）。候选用已在磁盘上的精确方法 `C-06/C-07/C-08` 作负例，并在 `negative_case` 标“同一条命令（shared-by-design）”；新测试通过步骤的 `-k` 执行。
5. **T03 的 C-06 兼容行加了 `-v` 以避免入口签名冲突。** 若 T03 的 C-06 与 T05 的 `EP-12` 使用完全相同的命令，`E_STEP_USES_LATER_ENTRYPOINT` 会把 T03 的步骤判为命中后置 T05 的入口。T03 兼容行加 `-v` 只改运行旗标，测试名不变；T05 的 `C-06` 与 PRD 原命令逐字保留。
6. **`arch check` 基线本身不是绿的。** 本会话只读运行 `python -X utf8 -m codist.arch check arch/ARCH-0001.md --root .`，退出 2：`closure_red_receipt.py` / `gate_pairing_core.py` 未映射、`dispatch.py` 791→826、`review_checks.py` 1817→1999、`submit.py` 712→782 增长未结算、`cross_dispatch_prior.py` 超过 400 行且不在基线，以及若干 planned 已落盘告警。图纸不修改 `arch/**`；T05 的预算必须由督导在施工前按既有流程结算/登记，不能把本图当作已结算额度。

## 7. 机器块一致性自检

- `revision: 3`；`prd` = `PRD-0001` rev52 / `8b10072b…`；`architecture.arch` = `ARCH-0001` rev69 / `99d5077c…`（与 `arch/ARCH-0001.md` 及账本 `arch.registered` 事件核实一致）。
- `tasks` 顺序 `T01/T02/T04/T03/T05`；`entry: T01`；`T01/T02/T04` 与 rev2 逐字相等。
- `T03` 写集四个文件；`T05` 写集十个文件；`T05` `created: []`。
- `EP-01…EP-16`、`W-01…W-23` 均可解析；`W-09`（T04）未改；每个入口有出边，每个声明模块可达。
- `expected` 中 T03 的 `X-06` 与 T05 的 `X-06` 同名：前者是 REQ-34 冻结行，后者是真正关闭 c1 的行；检查器没有全局唯一约束，语义以任务归属区分。
