# C10-M7 · DRW-0021/T02：提交合同与提交门

你是本仓施工 worker。只做本任务，不改图纸/ARCH/账本/注册表，不写 Git。先读文件，再写 red 测试，再做实现，最后写收据。

## 必读

- `AGENTS.md`（硬规矩、Git、代码纪律）
- `drawings/DRW-0021.md` §5（提交口径）、§6（@7 判据）、§7（未证明事项）
- `prd/PRD-0001.md` 机器块里的 REQ-140…REQ-152 与 AC-167、AC-168（用 `py -3` 解析 `codist-prd` 块即可）
- `src/codist/worker_runtime.py`（阶段闭集、派发三轴、`authorize_worker_request`、`append_worker_event`）
- `src/codist/worker_receipt.py`（`check_receipt` / `require_receipt_for_submit`）
- `src/codist/dispatch.py`（`parse_spec` / `once` 的现有三轴与派发字段）
- `src/codist/review_checks.py` 的 `gates()`（唯一 P0–P3 判定；提交门只消费它的 `dispatch` / `registration` 结论，不另写一套表）
- `src/codist/review_debt.py`（`rows`、`validate_p2`、`P2_PATH`；P2 债的落账表是 `reviews/P2-DEBT.json`）
- `src/codist/review_schema.py`（`SCHEMA`、`check_type`、`check_release_basis`；`@2` 报告与类型闭集）
- `tests/test_worker_contract.py`（现有 `Types` / `PromptDocs` / `Stage` / `Events` / `Budget` / `Receipt` / `Authority` / `SelfReview` / `Docs` 的写法与夹具风格）
- `tests/fixtures/worker/receipt/`、`tests/fixtures/review/p2-debt/`、`tests/fixtures/audit/waived/`

## 先修一个架构接缝（必须，先做）

`src/codist/worker_config.py` 现在在 `skill_drift()` 里 `from .worker_runtime import worker_events`，形成 io→service 违规。`arch check` 会报 `E_ARCH_LAYER_IMPORT`。

改成：`skill_drift(root, events)` 显式接收事件映射；`src/codist/doctor.py` 在调用处传 `worker_runtime.worker_events`（doctor 是 cli，允许依赖 service）。保留 finding 的 `path` 文案仍为 `worker_runtime.worker_events`，不要把来源名改成 worker_config。确认 `tests/test_worker_contract.py` 里 patch `worker_runtime.worker_events` 的 doctor 漂移用例仍绿。

## 交付物

### 1. `src/codist/submit.py`（新）

导出至少：

- `SubmitError(code, detail)`：`code` 用图纸/AC 点名的码：`E_STAGE_SKIP`、`E_SUBMIT_NO_REVIEW`、`E_SUBMIT_OPEN_FINDING`、`E_SUBMIT_DISPUTED`、`E_REVIEW_RECORD_STALE`、`E_FIELD_MISSING`、`E_FIELD_OUT_OF_RANGE`、`E_CAPABILITY`、`E_WORKER_TYPE_UNKNOWN`、`E_WORKER_KIND_MISMATCH`。
- `STAGE_CHAIN`：四类 worker 的固定阶段：
  - requirements: `("discussion", "prd")`
  - arch: `("arch",)`
  - management: `("milestones", "drawing")`（并列，不是先后）
  - code: `("build",)`
- `stage_chain(worker_type, artifact_kind, stage, *, completed=())`：校验类型/制品/阶段；requirements 提交 `prd` 但 `completed` 里没有 `discussion` → `E_STAGE_SKIP`；管理类的 `milestones` / `drawing` 互不越级；非法类型/制品给已登记码。返回规范化后的 stage。
- `submit_gate(root, submission, *, actor)`：制品类提交门，`submission` 至少含：
  `worker_type`、`artifact_kind`、`stage`、`artifact{path,sha256}`、`receipt`、`report`（`@2` 报告对象或 `None`）、`findings`（可选列表）、`p2_requests`（可选列表）、`waiver`（可选）。
  行为：
  - 讨论阶段（requirements + `discussion`）：`review=not_applicable`，不需要 report；仍要求收据；返回 `{"status":"submitted","review":"not_applicable"}`。
  - 非讨论制品阶段：缺 `@2` report → `E_SUBMIT_NO_REVIEW`；report 的 `type` 必须与 worker_type 匹配（requirements→prd、arch→arch、management→milestones|drawing、code→code）；report 的 `input.artifact.sha256` 必须等于当前 `artifact` 字节的 sha256，否则 `E_REVIEW_RECORD_STALE`。
  - findings 一律交给 `review_checks.gates(root, report=report, findings=..., now=...)` 判：P0/P1 未清 → `E_SUBMIT_OPEN_FINDING`；有未裁决 argue → `E_SUBMIT_DISPUTED`。不要自己写 P0–P3 表。
  - P2：`p2_requests` 每条必须含 `id`、`severity=p2`、`owner`、`due`、`artifact`、`summary`；缺字段或请求的 finding 不在 report/findings 里 → `E_FIELD_MISSING`/`E_FIELD_OUT_OF_RANGE`。每条请求还必须能在 `reviews/P2-DEBT.json` 找到同 id、同 owner、同 due 的条目（由督导落账），否则 `E_SUBMIT_OPEN_FINDING`。worker 自己把 P2 写进 P2-DEBT.json 不算接收。
  - `waiver`：只有 `actor.role == "supervisor"` 才允许；worker 提交 waiver → 调 `worker_runtime.authorize_worker_request(...)` 记 `capability.denied` 并抛 `E_CAPABILITY`。督导 waiver 只放行对应 finding，不能把 P0/P1 静默清零。
  - 提交必须调用 `worker_receipt.require_receipt_for_submit`（或同等的 `check_receipt`）校验收据与 `dispatch.requested`/`started` 的绑定；没有收据 / 摘要不一致 → 已登记码拒绝。
  - 返回 `{"status":"submitted", "review":"complete", "report_sha256":...}`。
- `sign(submission, *, by, at, capability_ref)`：只更新 `confirmation`，不动 `artifact.sha256` / report 绑定。返回新对象。
- `accept_code(root, submission, *, actor)`：代码 worker 专用。首次提交（无 report）返回 `status="completed"`，不要求 report；进入 accepted 前必须有 `type=code` 的 `@2` 报告且与代码内容哈希绑定；缺 report → `E_SUBMIT_NO_REVIEW`；满足才返回 `status="accepted"`。代码 worker 不走制品提交门。
- `register(submission, *, registry)` 或等价的最小注册适配：只做「已提交 + 已签署 + 门通过」后的注册动作；如果仓里已有 `drawing_registry` / `prd_registration` / `arch_register` 可复用，就调用它们，不要复制注册规则。若复用成本过高，可在 submit.py 里提供一个**纯状态转移** `register_submission(submission)`，但必须让 c5 证明「提交→签署→注册」三步都真实发生且顺序不可跳。

实现要防御性校验、类型明确、错误可分类；不要为未来预造抽象。

### 2. 测试：`tests/test_worker_contract.py`

追加两个类，类名和 case 名必须精确：

- `Lifecycle`，`test_c1`…`test_c7` 对应 AC-167/c1…c7。
- `Submit`，`test_c1`…`test_c11` 对应 AC-168/c1…c11。

另外加三条**不占 case 编号**的接缝测试（放在 `Submit` 里，名字自取）：
1. review type 与 worker_type 不匹配；
2. 缺收据不得提交；
3. 收据 `config` 摘要与 `dispatch.requested` 的 `config_digest` 不一致。

每个 case 必须断言退出码或异常码 + 账本/文件副作用，不许 `skipTest`、不许空断言。测试使用的夹具放 `tests/fixtures/worker/submit/`；需要真实账本时用临时目录 + `Ledger`，不要写仓库根账本。`@2` 报告可以直接构造最小合法对象，但必须能过 `review_schema.check_type` 且与内容哈希真实绑定。

AC 判据原文（必须逐条兑现）：

- AC-167/c1 讨论阶段无报告可提交（review=not_applicable）
- c2 PRD 阶段缺评审提交 → `E_SUBMIT_NO_REVIEW`
- c3 类型匹配但跳过本类型第一阶段 → `E_STAGE_SKIP`
- c4 提交后改内容 → stale 拒
- c5 提交→签署→注册合法路径通过
- c6 签署只改 confirmation 不判 stale
- c7 代码无报告提交进 completed，报告在 reviewing 补齐后才 accepted
- AC-168/c1 需评审阶段无报告 → `E_SUBMIT_NO_REVIEW`
- c2 P1 未闭环 → `E_SUBMIT_OPEN_FINDING`
- c3 讨论阶段豁免放行
- c4 argue 未裁决 → `E_SUBMIT_DISPUTED`
- c5 worker 发 `review.waived` → 拒并记 `capability.denied`
- c6 报告与内容哈希不符 → stale 拒
- c7 P0 未清 → 拒
- c8 worker 自挂 P2 债 → 拒
- c9 P2 齐备且督导已接收落账 → 放行
- c10 P2 漏 finding 或债务字段缺失 → 拒
- c11 申请字段齐全但督导未接收落账 → 拒

### 3. 收据与证据

- `dispatch/DRW-0021/T02/receipt.md`：逐条命令与退出码、7 条 Lifecycle 与 11 条 Submit 的对照表、stale 的哈希前后值、P2 移交与接收的两条落账引用（`reviews/P2-DEBT.json` 前后）、三条接缝测试。
- `dispatch/DRW-0021/T02/run/`：C-01 red、C-02 green、C-03 red、C-04 green、AC-167/c1…c7、AC-168/c1…c11、指定回归。日志首行写完整命令。
- red 必须真失败（`AssertionError`，`expect_exit=1`），green 必须 0，不许伪造。

## 验证命令

从仓库根运行，`PYTHONPATH=src`，Python 3.12+：

```
py -m unittest tests.test_worker_contract.Lifecycle
py -m unittest tests.test_worker_contract.Submit
py -m unittest tests.test_worker_contract.Lifecycle.test_c1   # … c7 逐条
py -m unittest tests.test_worker_contract.Submit.test_c1      # … c11 逐条
```

指定回归（必须全绿）：

```
py -m unittest tests.test_worker_contract.Types tests.test_worker_contract.PromptDocs tests.test_worker_contract.Stage tests.test_worker_contract.Events tests.test_worker_contract.Budget tests.test_worker_contract.Receipt tests.test_worker_contract.Authority tests.test_worker_contract.SelfReview tests.test_worker_contract.Docs tests.test_dispatch_events tests.test_skills_inventory tests.test_m6_review
```

不要跑全量套件，不要跑 `arch check`（新模块 rev25 未登记，预期红），不要写 `git`。

## 硬约束

- 不改 `review_checks.gates` 的判定；提交门只调用它。
- 不让 worker 自挂 P2、自己写 owner/到期、自己 waive。
- 不把代码 worker 塞进制品提交门。
- 签署不得判 stale；stale 只看内容哈希。
- 不改图纸、ARCH、`drawings/REGISTRY.json`、`ledger/` 根账本、`reviews/P2-DEBT.json` 根文件（测试夹具里的可以）。
- 只暂存你实际改的文件；不要 `git add -A`。

最后一行只写 `STATUS: done` 或 `STATUS: blocked`，并在上面写清阻塞对象与规则。
