# DRW-0016 / T02 施工结果（评审记录可核 + 签名身份绑定）

> 本轮只写 `src/codist/`、`tests/` 与 `dispatch/DRW-0016/T02/`；没碰 `prd/`、`arch/`、`docs/`、
> `drawings/`、`ledger/`、`reviews/`、`dispatch/AUDIT-2026-11-08/`、`dispatch/DRW-0016/T01/`；
> 没 `git add`、没 `git commit`、没改图纸、没自己判自己通过。

## 1 结论

T02 合同的两半都落地并实测：

- **REQ-108 / AC-132：评审记录必须可核**。`require_record` 现在对评审记录要求
  `conclusion`（闭集）+ `reviewer`（身份**且**独立性声明）+ `at`（带时区）+ `scope`（REQ/AC 范围摘要）
  四项；缺项 / 时点无时区 / 结论不是 `pass` 各自被拒并点名，`fail` 只能由 `debt_row` 落成债务。
  A1 的复现形态（只写 `conclusion` 的 stub）在测试里被构造并断言 `exit 2`、账本零 `arch.registered`。
- **REQ-109 / AC-133：签名身份必须绑定**。`confirm` 的签署者默认 `agent`；`operator` 必须带
  `operator@<时点或决定号>:<理由>` 的授权来源，否则拒 + 写 `capability.denied` 留痕。
  账本 `prd.registered` 新格式（`schema: codist/prd@2`）里 `confirmed_by`（签署者）与
  `validator`（`codist.prd`）是两个字段，缺一或互相顶替即拒（`ledger_core.validate_payload`）。
  只读校验可在不改任何文件的情况下复算摘要、核对签名与账本一致。

四条退出命令全部 exit 0（§5）。9/9 与 116/116 测试通过；PRD 侧仍是既有 10 条 `E_AC_UNREACHABLE` warn，
图纸 `--stage list` 仍 `pass`。

## 2 改了哪些文件、每处为什么

| 文件 | 改动 | 为什么 |
|---|---|---|
| `src/codist/review_placeholder.py` | 新增 `validate_review_record` / `review_facts` / `is_releasing` / `debt_row`；`require_record` 的评审记录分支改为「artifact 对得上 **且** 四项可核 **且** `conclusion=pass`」；模块 docstring 写清四项、闭集与债务口径 | REQ-108：A1 就是这里只比 `artifact{kind,id,rev,hash}`。判定只有一份，PRD/ARCH/图纸/里程碑四个注册门共用 |
| `src/codist/prd_registration.py` | 新增 `SIGNERS` / `DEFAULT_SIGNER` / `AUTHORIZATION_PATTERN` / `VALIDATOR` / `REGISTRATION_SCHEMA`、`IdentityError`、`signature_problems`、`confirmation_identity`、`identity_findings`；`write_confirmation` 的 `by` 默认 `agent`、先判身份再写盘、代签把授权来源写进 `confirmation.authorization` | REQ-109：A2 的根因是 `by: str = "operator"`。身份判据（签署者闭集、operator 必须有授权、授权来源格式）集中在这里，`prd check` 与 `prd register` 复用同一份 |
| `src/codist/prd.py` | `_registered_payload` 增写 `schema`/`validator`/`authorization`；新增 `_registered_event`、`check_signature_identity`、`_record_identity_denial`；`check_file` 接身份判定（两种 stage 都判）；`register_file` 对**新版本**做严格身份判定、对已注册重放只做「账本 vs 正文」一致性；`confirm(by, authorization)`；`confirm` 子命令加 `--by`/`--authorized-by`/`--at`/`--root`，拒绝时留痕并 exit 2 | REQ-109：没有显式授权时任何路径都不得写出 `confirmed_by=operator`；账本与实际签署者不一致即拒；越权代签要留痕（`capability.denied`） |
| `src/codist/prd_schema.py` | `confirmation` 允许可选 `authorization`（只判字符串类型，格式归 `prd_registration`） | 授权来源是同一事实里的第三个字段，形状层放行、语义层判定（R3：一处权威） |
| `src/codist/prd_checks.py` | `check_consistency` 的签署者闭集从 `== operator` 改为 `agent / operator` | 默认改成 `agent` 后，旧规则会把所有新签名判红；闭集之外的 `supervisor` 仍由这条拒 |
| `src/codist/ledger_shapes.py` | `prd.registered` 增三个**可选**键 `schema`/`validator`/`authorization` | 历史 203 条事件没有它们；必填面不动（ratchet），新格式事件的完整性由深校验锁住 |
| `src/codist/ledger_core.py` | 抽出 `_validate_prd_registered_payload`：历史 9 键照旧；带 `schema=codist/prd@2` 的事件必须同时有 `confirmed_by` 与 `validator`、`validator=codist.<module>`、两者不得同值、`operator` 必须带合法授权来源；`authorization` 出现即校验格式 | REQ-109：账本入口自己拒「混用/缺失」，不只靠调用方自觉；存量按 ratchet 不追溯 |
| `tests/test_audit_fixes.py` | `ReviewRecord` c1…c4 与 `SignIdentity` c1…c5 从 `_pending` 换成真实断言：临时根 + 真实子进程 CLI + 账本/字节副作用；新增夹具 helper | AC-132 / AC-133 的 case 命令就是这个文件里的方法。断言对象是退出码、拒绝码、账本事件与文件字节，不断言文案 |
| `tests/support.py` | 样例 PRD 的 operator confirmation 补 `authorization`；`write_review_record` 补齐四项（conclusion/at/scope/独立性） | 新判据下「operator 无授权」与「评审记录缺项」会让大量既有夹具误红；这是夹具补全，不是放宽判据 |
| `tests/test_review_placeholder.py` | 评审记录正例补四项；新增 `test_stub_review_record_is_refused` | 旧测试断言「四字段 stub 可过门」正是 A1 本身；保留正例、把 stub 反例钉住 |
| `tests/test_artifact_review.py` | 记录正例补四项（仍测 artifact 变更后记录失效） | 同上：让测试测它名字说的事，而不是 stub 可过 |
| `tests/test_prd_confirm*.py`（3 个） | `by="operator"` 的调用补 `authorization` | REQ-109 的显式授权要求；这三个测试测的是重算/幂等/不符，不是身份 |
| `tests/test_artifact_closure.py` | 夹具 PRD 的 operator confirmation 补 `authorization` | 同上；改的是夹具，不是判据 |

新增夹具（`tests/fixtures/audit/`，T02 的 `created`）：

| 路径 | 作用 |
|---|---|
| `identity/PRD-0001.md` | operator 署名、没有授权来源（AC-133 c2/C-03 负例，`prd check --stage list` 实测 exit 2） |
| `identity/delegated/PRD-0001.md` | agent 代签 + 显式授权来源（正例对照，exit 0） |
| `resign/PRD-0001.md` | 正文已改、旧 confirmation 摘要不符（T03 `--resign` 的输入；本轮只落夹具） |

## 3 关键判定口径（便于逐条对照 AC）

- **四项从哪读**：记录顶层或 `review` 子对象（历史记录把 conclusion/at/scope 放在 `review` 下）。
  用真实 `reviews/PRD-0001.rev28.review.json` 实测：四项都能识别。
- **「pass 系」按最严读法**：只有 `conclusion == "pass"` 放行；`pass-with-notes` 与 `fail` 都只登记为债务。
  依据是 REQ-108 / AC-132 / T02 `must_not` 的原文「结论不是 pass 的记录不得作为放行依据」，
  也与 `reviews/PRD-0001.rev28.review.json` 自己的 `release_semantics` 一致（该记录写明
  「REQ-108 明文不把 pass-with-notes 作为 pass 放行依据」）。这一点若督导要放宽成「pass 系含 notes」，
  是一行常量（`RELEASING_CONCLUSIONS`）的事，但需要先改合同。
- **占位不变**：`reviews/*.placeholder.json` 仍是「未评审→登记债务后放行」的既有路径（REQ-100/AC-122）；
  本轮堵的是**评审记录**这一路（A1 的 stub）。
- **ratchet 标记**：新写入的 `prd.registered` 带 `schema: codist/prd@2` 与 `validator`；
  历史事件没有标记，只按原必填面校验。`verify_chain` 因此对 203 条真实事件仍全绿。
- **代码只用已登记码**：`prd check` 侧把身份问题归到已登记的 `E_FIELD_OUT_OF_RANGE`
  （签署者/授权来源）与 `E_REGISTRY_MISMATCH`（账本与正文对不上）；评审记录侧的三个码
  （`E_REVIEW_RECORD_INCOMPLETE` / `E_REVIEW_TIMESTAMP` / `E_REVIEW_NOT_PASSING`）属于
  `E_REVIEW_` 前缀（impact 矩阵已把该前缀归给 `codist.review_placeholder`），没有新增 PRD 码表项
  （`docs/PRD.draft.md` §5.2 不在 worker 写权内）。

## 4 收据与演示（可重跑）

- `receipt.md`：命令/退出码、confirmation 与 payload 原文、越权痕迹位置。
- `exit_commands.txt`：§5 四条命令的原始输出（`run_exit_commands.py` 生成）。
- `demo_identity.out.txt`：默认 agent / 授权代签 / 两种拒签留痕 / 评审记录三反例的往返（`demo_identity.py` 生成）。
- `make_identity_fixtures.py`：夹具可由 `tests.support.sample_block()` 重新派生，摘要不手写。

## 5 四条退出命令的真实输出

`py -3 dispatch/DRW-0016/T02/run_exit_commands.py` 的真实输出（全文见 `exit_commands.txt`）：

```
CMD1_EXIT=0   # ReviewRecord(4) + SignIdentity(5) 共 9 条，全 ok
CMD2_EXIT=0   # test_prd_checks + test_prd_consistency + test_prd_cases_contract 共 116 条，OK
CMD3_EXIT=0   # prd check prd/PRD-0001.md：10 条 E_AC_UNREACHABLE warn，无 block
CMD4_EXIT=0   # drawing check drawings/DRW-0016.md --stage list：pass
```

CMD1 明细：

```
test_c1_complete_record_accepted ... ok
test_c2_stub_record_rejected ... ok
test_c3_fail_conclusion_not_releasing ... ok
test_c4_naive_timestamp_rejected ... ok
test_c1_default_by_agent ... ok
test_c2_no_impersonation ... ok
test_c3_unauthorized_substitution_rejected ... ok
test_c4_delegated_with_grant ... ok
test_c5_readonly_verifiable ... ok
Ran 9 tests ... OK
```

CMD3 的 10 条 warn（AC-13/16/18/21/23/24/26/28/41/73）与施工前逐字相同：既没新增也没消除。

## 6 回归面（实际跑过）

- 本轮直接覆盖的模块，最终一次实跑 **100 条全绿**：
  `tests.test_review_placeholder`、`tests.test_artifact_review`、`tests.test_prd_register`、
  `tests.test_prd_confirm`、`tests.test_prd_confirm_idempotent`、`tests.test_prd_confirm_mismatch`、
  `tests.test_ledger_schema`、`tests.test_event_payload_shapes`、`tests.test_ledger_read`、
  `tests.test_arch_register`。
- 真实账本 `py -3 -m codist.ledger verify --full` → exit 0（203 条历史事件在新形状表 + ratchet 下仍全链通过）。
- `tests.test_artifact_closure` 的 3 条 full-stage 断言当前红：多出一条 `E_AC_UNREACHABLE` **block**，
  来源是对方案正在改的 `prd_consistency.unreachable_acs`（REQ-112 的`按声明判可解析`），见 §7.6；
  T02 改的只是夹具 PRD 的 `authorization` 字段，与 AC 可解析门无关（改动前这 3 条是绿的）。
- 全仓 `unittest discover`：2344 条，剩余失败分三类，见 §7。

## 7 还没做 / 需要督导处理（按优先级）

1. **`prd confirm --resign` 没有实现（T02 步骤 C-04 仍红）**：`prd#resign` 是 T03 的 `authority_of`
   （REQ-111 / AC-135），T02 的 deliverable 里没有它。本轮按合同边界只落
   `tests/fixtures/audit/resign/PRD-0001.md` 输入夹具；C-04 的
   `py -3 -m codist.prd confirm --resign tests/fixtures/audit/resign/PRD-0001.md`
   现在 exit 2（`unrecognized arguments: --resign`）。等 T03 落地后 C-04 才能进收据。
2. **三个新 CLI 能力没有冻结基线条目**：`--by` / `--authorized-by` / `--at` 让
   `cli:codist.prd#opt:*` 从 332 增至 335。`docs/capability-baseline.json` 与
   `tests/test_capability_claim_binding.py`（硬编码 332）不在 worker 写权内，需要督导补 3 条
   （owner/due）并同步计数；`tests/test_code_capability_trace` 的 4 条基线断言同因失败。
   这是本轮唯一由我引入的跨面失败（6 条），不是判据漏洞。
3. **三个评审记录码还没进图纸码表**：`E_REVIEW_RECORD_INCOMPLETE` / `E_REVIEW_TIMESTAMP` /
   `E_REVIEW_NOT_PASSING` 目前只由 `review_placeholder` 产出（`E_REVIEW_` 前缀已归该模块）。
   按 R4 应登记到 `src/codist/drawing_codes.py` + `docs/DRAWING-CODES.md` §8.19；`docs/` 不在
   worker 写权内，且 `test_drawing_codes_have_fix` 要求码表与文档同步，所以本轮没有单方面加码。
4. **全仓其它失败与 T02 无关，均为既有/他人任务**（逐条核过原因）：
   - 其它 `_pending` 类（AcResolvability / EntryProducer / Resign / UpstreamPin / WaiverGrant，19 条 = T04/T03/T05 的活）；
   - `docs/PROGRESS.md` 与派生结果不一致（`plan --check`、`m5_progress`、`cli_exit`、`install_clean_env`、`contract_e2e` 的 plan 部分）；
   - `OWNERS`/`next`/`review_debt`/`review_record(real root)`：DRW-0016 已注册后所有权与债务清单未同步（督导侧）；
   - `portability` 的两条盘符：`tests/test_audit_fixes.py` 与 `tests/test_prd_cases_contract.py` 里 T01 的 `C:\Python312\python.exe` 反例字符串（T01 面）；
   - `contract_e2e` EP-04 同 §7.1；
   - `test_layers` 的 SyntaxError：`tests/test_code_capability_trace.py` 文件带 UTF-8 BOM（未被我改过）。
5. **未收紧的部分**（有意，避免越权）：占位路径仍可放行注册（登记债务，REQ-100）；评审记录「四字段」之外的
   评分/p0–p3/accepted 状态机按 REQ-108 本轮不做；`--resign` 的账本历史归 T03。
6. **并发提醒（实测撞到）**：本轮运行期间，另一个 worker 正在改 `src/codist/prd_consistency.py`、
   `milestones.py`、`arch_impact.py`、`drawing.py`（都不在我的写集内）。观察到两件事：
   ① 有一次四条命令全被带成 exit 1，原因是对方案 `prd_consistency.unreachable_acs` 暂时引用未定义的
   `_declared_paths`（NameError，与 T02 无关）；对方补上符号后复跑四条全 0（当前 `exit_commands.txt`
   即复跑结果）。② `tests.test_artifact_closure` 的 3 条 full-stage 断言现在多出一条
   `E_AC_UNREACHABLE` **block**——那是 T04 正在落地的 REQ-112「按声明判可解析」改动的中间态，
   不是 T02 的判据（T02 没碰 AC 可解析门）。
   **验收时请以 quiesced 工作区重跑四条命令为准**；我没有去「修」别人的半成品文件。

## 8 发现但没改的契约问题（留给督导判定）

- **ReviewRecord 为什么用 `codist.arch register` 做实跑**：四个注册门共用 `require_record`
  （`tests/test_artifact_review.py` 已锁共用），ARCH 是最小可注册制品；评审记录四个字段与
  `conclusion` 的判定在同一函数里，ARCH 门拒了就等于 PRD/图纸/里程碑门都拒。
  W-05 的负例命令 `codist.drawing check tests/fixtures/audit/review-stub/DRW-0001.md --stage list`
  需要的图纸夹具不在 T02 的 `created` 里（是出图侧 W-05 的输入），本轮没造；
  同一判据已由 `ReviewRecord` 的四条 case 与共享门覆盖。
- `review_placeholder` 对同一版本「占位 + 评审记录」并存时仍以占位为准（先到先判）。
  语义上没错（占位=债务），但账本读起来会像「评审过」；要区分得靠 T03 的 waiver/grant 事件。
- `debt_row` 产出的条目指向的版本在「被拒」时通常还没注册，而 `review_debt.validate` 要求
  条目指向已注册制品；所以「只能登记为债务」这一步目前是**判据 + 形状**，真正清账仍走
  `reviews/REVIEW-DEBT.json` 的人工/督导流程（REQ-57）。
- 只读校验者路径（AC-133 c5）现在要求账本可读：`prd check` 会为「这一版是否已注册」读一次账本。
  账本损坏时 `full` 阶段本来就会拒绝；`list` 阶段现在把读不到当作「未注册」并按新签名严格判
  （fail-closed，不静默放行）。
