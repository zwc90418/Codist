# DRW-0016 / T08 + T09（合批）：三轴 + review@2 契约 + 输入绑定/coverage/stale

你是本仓施工 worker。工作区 `F:\codist`（Windows，Python 3.12，只用标准库）。

T08 与 T09 同批：T09 的 `review_checks#bind_inputs` 要用 T08 算出来的三轴与 `@2` 形状，
分两轮做会来回改同一个 `review_schema.py`。逐任务仍各写收据与证据目录。

| 任务 | 认领 | 依赖 |
|---|---|---|
| T08 | AC-153（REQ-128，三轴由机器算）、AC-155（REQ-130，`codist/review@2`） | T07 已交付（`codist.review` 七子命令、能力表） |
| T09 | AC-154（REQ-129，输入绑定 / coverage / stale） | T07 + T08 的模型 |

## 一、现状（我实测，2026-11-14 18:40）

| 证据 | 命令 | 现状 |
|---|---|---|
| C-01(T08) | `py -m unittest tests.review_model.axes.probe` | **红**（期望）：`tests.review_model` 整棵不存在 |
| C-02(T08) | `py -m unittest tests.test_m6_review.ReviewAxes` | **红**：类不存在（`tests/test_m6_review.py` 620 行，只有 `ReviewEntry`） |
| C-03(T08) | `py -m unittest tests.test_m6_review.ReviewReport` | **红**：类不存在 |
| C-01(T09) | `py -m unittest tests.review_checks.bind_inputs.probe` | **红**（期望）：`tests.review_checks` 整棵不存在 |
| C-02(T09) | `py -m unittest tests.test_m6_review.ReviewInput` | **红**：类不存在 |
| 模块 | — | `src/codist/review_model.py`、`review_checks.py`、`review_store.py` **都不存在**；`review_schema.py` 只有 T07 的能力表/角色表（无 `@2` 报告形状） |

已有可复用件：`src/codist/review.py`（七子命令、`CAPABILITIES`、报告落盘路径 `reviews/`）、
`src/codist/review_schema.py`（`Capability`、`check_type`、`check_actor`、`check_capability`、
`ledger_event`、`actor_for`）、`src/codist/review_channel.py`（T02 的 probe/reuse/backoff）、
`src/codist/review_rubric.py`（如存在则复用，不要另造 rubric 版本常量）。

## 二、要做的事

### T08

1. **`src/codist/review_model.py`（新）**：`type` / `mode` / `stage` 三轴全部**从注册事实与账本**算出，读取侧只用
   `prd_registry` / `arch_registry` / `drawing_registry` / `milestones` / `ledger_store` 的既有入口，不新增事件类型。
   - `mode`：首版 `baseline`；有已注册上一版才允许 `delta`。**没有上一版时声明 `delta` 必须拒**（AC-153/c1）。
   - `stage`：闭集 = 无架构 / 架构完成 / 里程碑已确认 / 已出图未开工 / 已开工 / 已完工；报告声明与机器值不符即拒（c2）。
   - 一致时放行（c3）；报告缺 `mode`/`stage` 即拒（c4）。拒绝码用已登记码表里的码，不要新造码；
     判据函数签名写清 `(root, type, artifact)`，纯函数式、时钟从参数进。
2. **`src/codist/review_schema.py` 升 `codist/review@2`**：单份报告 JSON 字段
   `schema`、`type`、`mode`、`stage`、`input`、`coverage`、`findings[]`、`exits`、`conclusion`
   （`pass|pass-with-notes|fail`）、`reviewer`（身份 + 独立性声明）、`at`（带时区）、`brief`（≤600 字）。
   - 上限：单份 ≤64 KB、`findings` ≤40 条、`brief` ≤600 字（超限即拒，**不许为过限删 findings 或截断 brief**）。
   - 稳定排序 + 不带墙钟：同一输入快照下**校验与序列化逐字节可复现**。
   - `@1` 只读兼容：能读、能查，但**不得作为注册或派工依据**（AC-155/c4）。
   - 校验器返回 `(findings, canonical_bytes)` 之类可复用形状；`review.py` 的写报告路径改成走它（不要复制第二份上限常量）。
3. **`tests/review_model/axes/probe.py`**（连同每层 `__init__.py`）：**永久红收据**（`intent=red`，
   `expect_exit=1`）。写法照 `tests/review/main/probe.py`（T07-fix）：**先真实调用**被测入口、
   记录返回值/异常，然后**无条件** `self.fail(...)`，失败信息**逐字**为
   `test_c1 期待无上一版时拒绝 delta，review_model#axes 尚未实现，AC-153/c1`
   （即 `AssertionError: test_c1 期待无上一版时拒绝 delta，review_model#axes 尚未实现，AC-153/c1`）。
   这是本仓红收据惯例：即使本轮实现了三轴，这条探针**仍要退 1**，它记录的是"三轴尚未成为放行依据"这一缺口；
   交付后复跑必须是 exit 1（不是 skip、不是报错、不是 pass）。
4. **`tests/test_m6_review.py`** 加两个类（各 c1…c4，断言退出码/码/副作用，不写宽断言）：
   - `ReviewAxes`：c1 无上一版声明 delta 被拒；c2 声明 stage 与账本不符被拒；c3 三轴一致放行；c4 缺 mode/stage 被拒。
   - `ReviewReport`：c1 超 64 KB 或 41 条 findings 被拒；c2 缺 brief 被拒；c3 同一输入两次生成逐字节相同；c4 `@1` 不作放行依据。

### T09

5. **`src/codist/review_store.py`（新）**：按 `(kind, id, rev)` 读**已注册制品字节**并算哈希
   （`prd/PRD-0001.rev31.json` 这类封套与 `arch/ARCH-0001.rev17.json`、图纸同理），
   返回 `{label, sha256, bytes_len, path}`；读不到即拒（不退回工作稿）。只读。
6. **`src/codist/review_checks.py`（新）**：`bind_inputs(root, report, scope)`：
   - 绑定：制品字节哈希、上游 PRD/ARCH 的 `(id, rev, hash)` pin、rubric 版本、材料清单哈希；
   - `coverage` 必须覆盖 `scope` 的锚点 / REQ / AC / task，缺项即拒（AC-154/c3）；
   - 任一哈希与当前注册版本不符 → 判 `stale`、结论作废、**不得降级成 warning**（c2）；
   - 报告缺 `input` 哈希即拒（c1）；完整覆盖放行（c4）。
   - 这是 T12 三道门要复用的**同一处判定**，所以函数要可被 `review.py` / `dispatch.py` /
     `prd_registration.py` / `closure.py` 直接 import，不要在 CLI 层再写一份。
7. **`tests/review_checks/bind_inputs/probe.py`**（连同每层 `__init__.py`）：永久红收据，退 1，
   失败信息**逐字** `test_c1 期待缺 input 哈希被拒，review_checks#bind_inputs 尚未实现，AC-154/c1`。
   写法同 T08 第 3 条（先真实调用再无条件 fail）。
8. **`tests/test_m6_review.py`** 加 `ReviewInput`（c1 缺 input 哈希被拒、c2 评审后改制品判 stale 并拒、
   c3 coverage 缺一条 AC 被拒、c4 完整覆盖放行）。夹具用 tempfile，跑完即删。

## 三、硬规矩

1. 只写：`src/codist/review_model.py`、`src/codist/review_store.py`、`src/codist/review_checks.py`、
   `src/codist/review_schema.py`、`src/codist/review.py`（只改"写报告/校验"接线）、
   `tests/review_model/`、`tests/review_checks/`、`tests/test_m6_review.py`、
   `tests/fixtures/`（新夹具）、`dispatch/DRW-0016/T08*/`、`T09/`。
2. 不碰 `prd/`、`arch/`、`drawings/`、`ledger/`（真实账本）、`reviews/`（真实仓库）、`skills/`。
3. 不 Git（不 add/commit/reset/checkout/clean）。
4. 不伪造证据；`gates.log` 只许命令/工具追加（`out=` + sha256、`ANNOTATION` 不写精确时刻）。
5. **不许 skipTest、空断言、`assertTrue(True)`；不许改既有测试（`ReviewEntry` 的 c1…c4 必须继续绿）**。
6. 新 CLI 子命令/新码表项才算"新增能力"：本轮**不得新增** `codist.review` 子命令；
   若确需新拒绝码，先写 `dispatch/DRW-0016/T08-T09/propose.md` 再停。
7. 报告只能在评审产物落盘后写；`report.md` 首行 `STATUS: done`。
8. 时间只从参数/夹具进；不许 `datetime.now()` 出现在判定路径。

## 四、要读的文件

- `drawings/DRW-0016.md`（rev4）T08/T09：`deliverables` 的 `shape`、`steps`、`done_when.fail`、`must_not`。
- `reqdiscuss/codist/2026-11-11-m6-review.md` §「三轴」「输入包、哈希绑定与覆盖声明」「报告契约 codist/review@2」。
- `prd/PRD-0001.md` 的 AC-153 / AC-155 / AC-154 原文（cases 命令逐字）。
- `arch/ARCH-0001.md` 里 `codist/review@2` 的契约段（若有）与 `src/codist/review.py` 现有写报告路径。
- 只读样板：`src/codist/prd_registry.py`、`arch_registry.py`、`drawing_registry.py`、`ledger_store.py`。

## 五、证据

```bat
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8

:: T08 -> dispatch/DRW-0016/T08/run/
py -m unittest tests.review_model.axes.probe                 > run/01-axes-probe.out 2>&1   :: 期望 exit 1
py -m unittest tests.test_m6_review.ReviewAxes -v            > run/02-review-axes.out 2>&1
py -m unittest tests.test_m6_review.ReviewReport -v          > run/03-review-report.out 2>&1
py -m unittest tests.test_m6_review.ReviewEntry -v           > run/04-review-entry-regress.out 2>&1

:: T09 -> dispatch/DRW-0016/T09/run/
py -m unittest tests.review_checks.bind_inputs.probe         > run/01-bind-probe.out 2>&1   :: 期望 exit 1
py -m unittest tests.test_m6_review.ReviewInput -v           > run/02-review-input.out 2>&1
```

合批的门（`dispatch/DRW-0016/T08-T09/run/`）：

```bat
py -m unittest discover -s tests -t .                > run/90-unittest-all.out 2>&1
py -m codist.plan --check                            > run/91-plan.out 2>&1
py -m codist.claims check                            > run/92-claims.out 2>&1
py -m codist.drawing registry rebuild --check        > run/93-registry.out 2>&1
py -m codist.drawing check drawings/DRW-0016.md      > run/94-drawing16.out 2>&1
py -m codist.prd check prd/PRD-0001.md               > run/95-prd.out 2>&1
py -m codist.review_debt check                       > run/96-review-debt.out 2>&1
py -m codist.doctor --skills                         > run/97-doctor.out 2>&1
```

口径：01 两条**期望 exit 1**（红收据，消息逐字见上）；02/03/04 与 90…97 全 exit 0。
全量基线 **2777 tests**；你新增测试后写实际数字（`Ran NNNN` / `OK`）。
**不许对真实仓库根跑 `codist.closure check`**（会写账本）。

## 六、自评审（必须）

`review-task-r1.md`：让评审者只读审查——①三轴是否真从注册事实/账本算，有没有让报告自证；
②`@2` 的上限/排序/逐字节复现是否有真断言，`@1` 是否真被排除在放行之外；
③`bind_inputs` 是否把 stale 降级成 warning、或只绑路径不绑字节；
④两条探针是否"先真实调用再无条件 fail"且消息逐字一致；
⑤有没有改 `ReviewEntry` 或其它既有测试。**评审者只读、不跑测试套件。**

```bat
Get-Content dispatch/DRW-0016/T08-T09/review-task-r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DRW-0016/T08-T09/codex-r1.md -
```

P0/P1/P2 修完再复审，直到 0/0/0。

## 七、回执

- `dispatch/DRW-0016/T08/receipt.md`：逐条命令 → 退出码 → AC-153/AC-155 的哪条 case；三轴推导依据
  （读的是哪几个注册表/事件）；同一输入快照下两次生成的字节对照（长度 + sha256）。
- `dispatch/DRW-0016/T09/receipt.md`：逐条命令 → 退出码 → AC-154 的哪条 case；评审前后制品哈希；
  coverage 对照（scope 里每条 AC/task 是否被覆盖）。
- 两份 `report.md`（各首行 `STATUS: done`）：结论、证据表、评审计数、已知边界。
- 全部写完后发一条：
  `py scripts/send_session.py --session-id session-5e9d7bf4-5488-4182-b7fd-4454d82028e6 --text "DRW-0016/T08+T09 done: dispatch/DRW-0016/T08/report.md, T09/report.md"`
