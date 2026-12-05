STATUS: done

# DEBT-REVIEW-A 回执：6 张历史图纸的真实 codex 评审记录

## 结论

- **6/6 张图全部 `fail`**：0 P0、**20 P1**、15 P2、1 P3，共 **36** 条 findings。
- 6 份原始评审报告、6 份 `codist/review@2` 记录、`findings.json` 均已落盘；所有记录通过 `review_schema.validate_report`，记录内 `input.artifact.sha256` 与图纸当前字节**逐张一致**。
- 6 份记录的 `registration` 自检**全部为 `fail`**（如实记录，未改写）：
  1. 评审结论本身是 `fail` 且带未清 P1，按策略 fail 只能登记为债；
  2. 工具侧历史绑定问题：默认 `gates` 对已注册制品读快照取“必需 pin”。这些图注册快照钉的是 **PRD rev17 / ARCH rev3**，`_required_pin_missing` 要求报告含这些历史 pin，而 `_check_pins` 又拒绝任何早于最新版的 pin；同时 pin 的 ARCH rev18 尚未注册（build 时 latest=rev17）。因此**默认调用下任何 pin 组合都无法让历史图通过注册门**。新增的 `required_pins=` 显式入口可替换“读快照”这一步，但它面向的是“本次要注册的新版本”，对已注册历史图的补审记录用它会绕过该图自己声明的上游，语义不成立；本轮不用它。这是工具口径问题，不是本轮评审结论；未改 `src/`。
- 评审基准：PRD-0001 **rev32**（`ce1a577a…`）；`arch/ARCH-0001.md` 评审时为 **rev18 工作稿**（`fed7b623…`，注册投影 latest=rev17）。记录 `brief` 已写明。
- 图纸只读：**findings 只登记，未修**。未改 `drawings/`、`prd/`、`arch/`、`ledger/`、`src/`、`tests/`、`reviews/P2-DEBT.json`、`reviews/REVIEW-DEBT.json`；**没 Git**。

## 每张图的调用与结论

统一调用（逐张独立跑，未合并）：

```bat
Get-Content dispatch/DEBT-REVIEW-A/prompts/<ID>.r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DEBT-REVIEW-A/reviews/<ID>.rev<N>.r1.md -
```

| 图 | rev | codex 调用/输出 | exit | p0 | p1 | p2 | p3 | 结论 | `review.json` | registration |
|---|---|---:|---:|---:|---:|---:|---|---|---|---|
| DRW-0001 | 28 | `dispatch/DEBT-REVIEW-A/reviews/DRW-0001.rev28.r1.md` | 0 | 0 | 4 | 2 | 0 | fail | `reviews/DRW-0001.rev28.review.json` | fail |
| DRW-0002 | 25 | `dispatch/DEBT-REVIEW-A/reviews/DRW-0002.rev25.r1.md` | 0 | 0 | 3 | 3 | 0 | fail | `reviews/DRW-0002.rev25.review.json` | fail |
| DRW-0003 | 16 | `dispatch/DEBT-REVIEW-A/reviews/DRW-0003.rev16.r1.md` | 0 | 0 | 4 | 4 | 0 | fail | `reviews/DRW-0003.rev16.review.json` | fail |
| DRW-0004 | 5 | `dispatch/DEBT-REVIEW-A/reviews/DRW-0004.rev5.r1.md` | 0 | 0 | 4 | 1 | 0 | fail | `reviews/DRW-0004.rev5.review.json` | fail |
| DRW-0011 | 1 | `dispatch/DEBT-REVIEW-A/reviews/DRW-0011.rev1.r1.md` | 0 | 0 | 2 | 3 | 0 | fail | `reviews/DRW-0011.rev1.review.json` | fail |
| DRW-0012 | 1 | `dispatch/DEBT-REVIEW-A/reviews/DRW-0012.rev1.r1.md` | 0 | 0 | 3 | 2 | 1 | fail | `reviews/DRW-0012.rev1.review.json` | fail |

`codex-cli 0.160.0`，模型 `gpt-6-astra`，`reasoning_effort=high`，`-s read-only`。六张图的正式运行退出码均为 **0**；报告均为实际运行产出，未伪造。

codex 会话 id：`DRW-0001` = `01a1e047-4ca1-7290-a3c1-8b4a6fee9529`；`DRW-0002` = `01a1e04d-d5dc-7422-b953-232cd7c5eb58`；`DRW-0003` = `01a1e042-502d-77d0-baaa-1f30c2341bf9`；`DRW-0004` = `01a1e03d-6415-75e1-99a1-65a43168fb9f`；`DRW-0011` = `01a1e042-5016-75f0-8995-aac093343d51`；`DRW-0012` = `01a1e047-4cae-7943-8c44-c10c559ac86d`。

DRW-0004 说明：首次运行跨越了 ARCH rev18 工作稿落地，基准漂移，已留档 `run/DRW-0004.r0.md` 并作废；正式记录取第二次 `r1`（同一题目、ARCH rev18 基准）。

## 记录与字节哈希

| 记录 | 记录文件 sha256 | 记录内 artifact sha256 | 与 `drawings/<ID>.md` 字节 |
|---|---|---|---|
| `reviews/DRW-0001.rev28.review.json` | `73ef0318e954959c5f0bc45ef97843d9c50e688fde942119736a610a267d3b1e` | `ee442c1b18bd65242ca33fd064f6ca990668974bcd7d73f2457039965ec931b9` | 一致 |
| `reviews/DRW-0002.rev25.review.json` | `8660afd81219599fea674cd3f0118cfa575de29b8e7e1ca8852c58b929f6357b` | `482590d7e31941b76eddf47ecf52660a696621678a11090fc167d0da5394b6df` | 一致 |
| `reviews/DRW-0003.rev16.review.json` | `3cf762c7323c606f5ca8e6d577bede605eaf7f6c63b6fc869c131cafbc539f27` | `60d6c25b33e776ff58dc362b4a608e3350c5b4c97e297ed4dac4299471ab4621` | 一致 |
| `reviews/DRW-0004.rev5.review.json` | `a18e43944679b98260597ecd194135ee28fdc70d44e91ea421fcb4e8c29113fe` | `d7168571c52cd1ed86ce91d30c1d572b248f792d669253dd57e037b5440de2d9` | 一致 |
| `reviews/DRW-0011.rev1.review.json` | `ceccf97207555afacd488ac9ff6218cf4a7082d6d35aa330d4bd5705710132e9` | `3be0224e30bf9c1dbc38e57b96b6d9cf41903bd6fb8fa793e040a1bfc55832bf` | 一致 |
| `reviews/DRW-0012.rev1.review.json` | `873f6a175c185c548c1d59c4a5c2afaa0b1223399ded0e083c2ee2201bbc27bf` | `dd4d67fa7833c7e5946686babd0877209e7437b8492607827ab9b9a57ce3a59c` | 一致 |

`input.materials` 已含图纸本身、注册快照、`arch/ARCH-0001.md`、`prd/PRD-0001.md` 与本题；`input.pins` 为 PRD rev32 + ARCH rev18。`mode`/`stage` 由 `review_model.axes` 实测：`delta` / `已出图未开工`。

## P0/P1 明细（逐条；P0=0）

> 定位写法：正文问题用 `drawings/<ID>.md:line`；机器块内的问题用 `#codist-drawing...` JSON 节点路径（比行号稳定，评审报告原文即此写法）。两类都能唯一定位到被评字节。

### DRW-0001 rev28（P1×4）
- `drawings/DRW-0001.md#codist-drawing.tasks[0].traces.req_refs` — T01/D-17 声明 REQ-48，但本任务 traces 缺少该需求。
- `drawings/DRW-0001.md:1955` — T05 要求未声明空新文件放行，所指测试却以拒绝为通过条件。
- `drawings/DRW-0001.md:2593` — C-17 允许两条已知历史越界，不能证明 X-10 要求的逐条零越界。
- `drawings/DRW-0001.md:2599` — C-19 接受 validator actor，不能证明 REQ-03 要求的发起角色 actor。

### DRW-0002 rev25（P1×3）
- `drawings/DRW-0002.md#codist-drawing.tasks[11].expected[0]` — 里程碑负例的首行拒绝码未被自动验收，同为退出 2 的错误原因可假绿；T07/C-05 同受影响。
- `drawings/DRW-0002.md#codist-drawing.tasks[9].steps[15]` — 干净安装测试可跳过关键验证并返回 0，步骤未拒绝 skip。
- `drawings/DRW-0002.md#codist-drawing.tasks[9].traces` — T10 交付 AC-65 收据，但任务追溯缺 REQ-49／AC-65，D-03 仅引用 REQ-05。

### DRW-0003 rev16（P1×4）
- `drawings/DRW-0003.md:426` — W-07 引用不存在的 `tests.test_closure_event`，预期成功会假红。
- `drawings/DRW-0003.md:890` — T03 以码表测试证明收口拒绝输出有码及 fix，实际未覆盖该行为，会假绿。
- `drawings/DRW-0003.md:1372` — T07 全量回归判据只运行一个测试模块，无法证明 1000+ 用例全绿。
- `drawings/DRW-0003.md:1326` — T07 缺少本仓账本前后比较；合法误追加仍能通过链校验。

### DRW-0004 rev5（P1×4）
- `drawings/DRW-0004.md#codist-drawing.architecture.wiring` — 多条接线命令的预期退出码错误或互斥，参数解析拒绝也被误当作接线证据。
- `drawings/DRW-0004.md#codist-drawing.tasks[0].steps[1]` — AC-92 指定测试未验证移交、属主变化及收口后拒派工，关键行为失效仍可能通过。
- `drawings/DRW-0004.md#codist-drawing.tasks[2].expected[0]` — AC-94 仅检查缺输入时的首行正则，未验证 expect_code、退出码及半账本场景，存在假绿。
- `drawings/DRW-0004.md#codist-drawing.tasks[3].traces` — T05 引用 AC-55，但任务及收据产出物均缺少其对应 REQ-39 的回指。

### DRW-0011 rev1（P1×2）
- `drawings/DRW-0011.md:219` — W-01～W-13 用参数错误代替断线负例，内部接线未被检验也可通过。
- `drawings/DRW-0011.md:704` — T02 收口命令未执行真实闭集外码拒绝反例，该拒绝能力回归时判据可假绿。

### DRW-0012 rev1（P1×3）
- `drawings/DRW-0012.md:417` — W-11～W-14 将业务拒绝退出码误写为 3，且未约束拒绝码，存在假红及无关错误假绿。
- `drawings/DRW-0012.md:1088` — T04 要求拒绝全部 n−1/n/n+1，与合法上一版 `--of` 正例冲突，绑定测试也未证明该断言。
- `drawings/DRW-0012.md:1486` — T06 close/reopen 直接复用持久夹具，重复验收耗尽重开预算后会假红。

## findings.json 汇总

`dispatch/DEBT-REVIEW-A/findings.json`：`codist/debt-sweep@1`，group=A，**6 个 item / 36 条 findings**。

| 图 | p0 | p1 | p2 | p3 | 结论 |
|---|---:|---:|---:|---:|---|
| DRW-0001 | 0 | 4 | 2 | 0 | fail |
| DRW-0002 | 0 | 3 | 3 | 0 | fail |
| DRW-0003 | 0 | 4 | 4 | 0 | fail |
| DRW-0004 | 0 | 4 | 1 | 0 | fail |
| DRW-0011 | 0 | 2 | 3 | 0 | fail |
| DRW-0012 | 0 | 3 | 2 | 1 | fail |
| **合计** | **0** | **20** | **15** | **1** | **6 fail** |

P0/P1 条目均带 `owner:"supervisor"`、`due:"2026-12-31"`；未降级、未删条目。

## registration 自检（如实为 fail）

逐张跑 `review_checks.gates(report=记录, artifact={kind,id,rev,path,sha256,bytes_len,scope}, due="2026-12-31")`，6 张均为 `fail`。本节结果对应的 `src/codist/review_checks.py` sha256 = `1ece0418479c2d2e3f0f4c39f4cb279a853c3e048f3eaff87415d4554946b563`（收尾时版本；并发施工可能继续改该文件，结果以该 sha 为准）。共性原因：

- `/conclusion`：`fail` 不能注册（`E_FIELD_OUT_OF_RANGE`），且 `/findings` 有未清 P1（`E_MILESTONE_NOT_READY`）。这是评审结论的直接后果。
- `/input/pins`：已注册图纸快照声明 **PRD rev17 / ARCH rev3**，`_required_pin_missing` 要求报告含这两条；但 `_check_pins` 又要求每条 pin 等于最新版（PRD rev32 / 当时 ARCH rev17）。两者不可同时满足，历史图的 review 记录因此结构性无法通过注册门（DRW-0004 快照无 ARCH pin，仍有 PRD rev17 一项）。
- `/input/pins/1`：报告 pin 的 ARCH rev18 在 build 时尚未注册（latest=rev17），被 `_check_pins` 判 stale。ARCH rev18 注册后该条会消失，但上面的历史 pin 冲突仍在。

本轮未改 `src/`、未注册 ARCH、未改任何图纸；此 fail 是工具口径与评审结论的真实结果，不是记录错误。

注：`py -m codist.review check --type drawing` 走的是旧的顶层 `artifact` 读取面，连 `reviews/PRD-0001.rev32.review.json` 也判“缺 artifact{kind,id,rev,hash}”，故不作为本轮判据；本轮自检用任务指定的 `review_checks.gates`（结果如上）。该 CLI 输出留在 `run/review-check-drawing.*`，未据此改写任何记录。

## 边界与未碰

- 只写：`dispatch/DEBT-REVIEW-A/**`、`reviews/DRW-0001.rev28.review.json`、`reviews/DRW-0002.rev25.review.json`、`reviews/DRW-0003.rev16.review.json`、`reviews/DRW-0004.rev5.review.json`、`reviews/DRW-0011.rev1.review.json`、`reviews/DRW-0012.rev1.review.json`。
- 明确未碰：`drawings/`、`prd/`、`arch/`、`ledger/`、`src/`、`tests/`、`reviews/P2-DEBT.json`、`reviews/REVIEW-DEBT.json`；未运行测试套件；**没 Git**。
- 评审报告原文在 `dispatch/DEBT-REVIEW-A/reviews/`；codex 运行日志与 gate 输出在 `dispatch/DEBT-REVIEW-A/run/`。
