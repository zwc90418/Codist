# RUN10B-REV2：修 DRW-0001 rev2 的 write/verify 语义与负例、消费者 P2

你在 `E:\codist_run10b` 沙箱工作。目标是把已注册的 `DRW-0001` rev1 修成 **rev2**：
只改图纸，不改工具/skill/PRD/ARCH/账本；修完必须过 `drawing check --stage list` 与
`full`，并写 `F:\codist\dispatch\RUN10B-REV2\` 的报告与收据，停下等 astra 复审。

## 事实（可复核）

- 已注册：`DRW-0001` rev1，`drawing.validated` seq5；快照在
  `E:\codist_run10b\drawings\DRW-0001.md` 与 `DRW-0001.rev1.json`。
- 督导事后 astra 复核（`F:\codist\dispatch\RUN10B\codex-post.md`）判
  **P1=1 / P2=2 / P3=1**，不是注册失败，是语义错误：
  - **P1**：图纸正文说 T03 经 API 触发 append、T05 经 append 触发轮转，`verify` 只验证结果；
    但 W-05 把 `verify --payload-limit` 接到 `ledger_store#append`，W-09 把 `verify --full`
    接到 `ledger_store#rotate`；W-08 又把 `events → verify` 画成读取链。
    冻结参照里 `verify` 只读（`tool/src/codist/ledger.py`、`ledger_store.py`）。
  - **P2-1**：W-04 用坏 hash 证明 `ledger_shapes#violations`，但参照先在
    `ledger_core.py:955` 拒绝；W-11 把 `E_HEAD_MISMATCH` 归给纯 `fold`；
    W-14 用非法 SQL 证明 `query → render`；W-01/02 的 `E_CMD_NOT_PORTABLE`
    不能从冻结哈希函数推出。
  - **P2-2**：T08 把早期测试文件、写锁、append 集中列为只读 `plan#main` 的消费者输入；
    同时 W-13/W-14 已声明图内使用 query/render，二者仍以“未来消费者”豁免。
- `codist.ledger` CLI 只有 `rotate` / `verify` / `recover`，没有 `append` 子命令；
  写侧的真实边界是 `ledger_store.append` API。可参考 `drawings/DRW-0021.md` 的
  `kind:"api"` 入口形状，但不要照抄无关内容。

## 要改成什么

### 1. P1：写侧与读侧分开

- 把 T03 的入口改成**真正承载 append 写请求**的边界：`kind:"api"` + 真实测试/入口，
  W-05 从该入口到 `ledger_store#append`；**不得**再用 `codist.ledger verify ...`
  作为写入口。
- 把 T05 的入口改成**真正承载 rotate** 的边界：`kind:"api"` + 真实测试/入口，
  W-09 从该入口到 `ledger_store#rotate`；**不得**再用 `verify --full` 当轮转入口。
- `verify` 入口（EP-01/02/04 等）只保留只读校验/读取边；W-08 要么删掉，要么改成
  真正的读取/校验关系，不能声称 verify 写账本。
- 正文里所有“verify 触发 append/rotate”的句子改成“API/写入口触发；verify 只观察结果”。

### 2. P2-1：负例必须打到声明的目标边

- W-04：用**哈希正确、payload 非法**的事件证明 `ledger_shapes#violations`，
  不要让 `ledger_core` 先以坏 hash 拒绝。
- W-11：`E_HEAD_MISMATCH` 归到验链/HEAD 边界（如 `ledger_store#verify` 或
  `ledger_core#verify_chain`），不要归给纯 `fold`。
- W-14：非法 SQL 的负例断言“不进入 render”；render 另用合法查询证明。
- W-01/02：`E_CMD_NOT_PORTABLE` 归到明确的路径合同入口/函数，不要归给
  `canonical#content_hash` 的冻结哈希。
- 每条负例写清输入、首先拒绝的组件、产品码、禁止的副作用；不要为过门统一换码。

### 3. P2-2：T08 消费者归属

- 早期测试文件、写锁、append 等只归到真正运行它们的步骤；
  `plan#main` 只认真实依赖。
- W-13/W-14 已声明图内 query/render 的，删掉“未来消费者”豁免；
  只有确实没有图内消费者的末端产物保留 `not_consumed{owner,reason}`，并写清理由。

### 4. 版本与注册

- 图纸 `revision` 升到 **2**；`confirmation.by="supervisor"`，
  `capability_ref` 写：“operator 2026-11-21 要求修复 RUN10B 暴露的 P1/P2；
  范围仅 E:\codist_run10b 的 DRW-0001 rev2；不代表 operator 亲签或开工许可。”
  `drawing_hash` 用工具报出的当前值。
- 需要时更新 `reviews/DRW-0001.rev2.placeholder.json`（artifact hash 必须与 rev2 一致）；
  首次 rev2 注册若要求 `dispatch/DRW-0001/dry-run.md`，按合同补，不要删缺口。
- 保持 8 任务、13 AC、26 case；26 条原始 case 的命令与 `expect_exit` 逐条保留，
  不删任务/步骤/交付物/case。步数可变，但必须在报告里说明变化。

## 执行顺序

1. 读 `AGENTS.md`、`run/04-drawing.prompt.md`、`drawings/DRW-0001.md`、
   `prd/PRD-0001.md`、`tool/src/codist/{ledger,ledger_store,ledger_core,canonical,drawing_relations}.py`、
   `dispatch/RUN10B/codex-post.md`。
2. 先改机器块与正文，再跑：
   `.\plugins\codist\bin\codist.cmd drawing check drawings/DRW-0001.md --stage list`
   到 0。
3. 写/更新 placeholder 与 dry-run（若合同要求），再跑 `full`；`full` 最多 3 次，
   仅 `E_CONFIRMATION_*` 可按授权补签重跑；其它拒绝按 `fix` 改表达，不删内容。
4. 每次调用追加 `E:\codist_run10b\run\gates.log`，行首 `RUN10B-REV2 | ... | exit=N`。
5. `full` 通过后核对 `REGISTRY.json` 为 rev2、账本新增 `drawing.validated` rev2；
   记录 `drawing_hash`。

## 产物（写到 F:\codist\dispatch\RUN10B-REV2\）

- `worker-report.md`：首行 `STATUS: done`；≤1 屏；P1/P2 逐条怎么修、8/57/36/13/26
  是否保持、full 次数、注册 hash、未证明事项。
- `receipt.md`：逐条命令 + 退出码 + 摘要；路径写 `E:\codist_run10b\...`。
- `gates.log` 拷贝与 `DRW-0001.rev2.candidate.md` 拷贝。

## 边界

只改沙箱 `drawings/DRW-0001.md`、`reviews/DRW-0001.rev2.placeholder.json`、
`dispatch/DRW-0001/**`（若合同要求）、`run/gates.log`、`docs/progress.md`；
不写 `F:\codist` 的源码/skill/图纸；不写 Git；不跑冷启动复跑；不发起评审。
修完停下，等督导用 `scripts/review_sandbox.py` 跑 astra。
