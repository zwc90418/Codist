# PRE-M6 清账轮报告（2026-11-07）

## 0. 结论

**可交付。** 四项账全部清掉，逐项有可复跑收据：

| 项 | 结果 | 主要证据 |
|---|---|---|
| W1 影响面 hold 自锁 | `minor` 在 `milestone_confirm` 不再自锁；受影响里程碑改由 `milestone_close` 挡；`status`/`check_hold` 同源 | 45 条定向测试；`w1_replay` confirm=0 / close=2 / 首行 `E_IMPACT_HOLD` |
| W2 豁免到期 | 过期降级为 `E_PORT_EXEMPTION_EXPIRED` finding（退 2）；坏表仍退 3；真实仓库 `--all` 退 0 | 42 条定向测试；`清理 0 处，冻结 72 处` |
| W3 能力基线迁回 | 8 项进 `docs/capability-baseline.json`（332 项）；派生清单删除；棘轮仍 0 | 52 + 18 条定向测试；`found=8/8`；PRD 仍 10 warn |
| W4 `claims --reset` | 确认值必须匹配 `operator@<时间或决定号>:<理由>`；坏值退 2、字节不变、合法值回显 | 10 条定向测试 |

- 全量：`Ran 2285 tests in 306.976s` / `OK` / 无 skip。
- 12 条整轮门禁：**12/12 退 0**（逐条见 §4）。
- `git diff --exit-code -- prd arch drawings ledger reviews reqdiscuss` → 0；
  `claims.json` sha256 仍 `875a35f4…b457`；账本仍 189 行。
- codex：round1 `P0=0 P1=2 P2=3` → 修完后 round2 **`P0=0 P1=0 P2=0`**。
- 本轮**未写账本、未注册、未跑 closure 写入口、未做 `git add/commit/checkout/stash`**。

## 1. W1 影响面 hold 自锁

**改了什么。** `src/codist/arch_impact.py` 抽出单一判定面：

- `evaluate_state()` 产出等级、记录、四条通道与未过期授权；
- `_channel_table()` 是通道可用性的唯一来源；
- `_point_hold()` 把通道与四个阻塞点的基础规则合并；
- `check_hold()` 只负责把 `_point_hold()` 的结果变成 `E_IMPACT_HOLD`；
- `channel_states()` / `status()` 从 `evaluate_state()` 取同一份通道表。

语义：`minor` 在 `milestone_confirm` 不再因 `affected.milestones` 挡；`milestone_close`
仍按受影响里程碑挡；`major` 基础行为不变；① 只解除确认，②/③ 四点全放行，④只放行授权项。
参照对由 `pair_history()` + `held_pair()` 从账本历史与 `arch/impacts/` 记录推导
（上一份有影响记录的组合；没有才退回自举 `(PRD rev19, ARCH rev4)`），不再固定自举对。

**证据。**

```text
$ py -3 -m unittest tests.test_milestones tests.test_arch_impact tests.test_milestone_hold
    Ran 45 tests in 1.626s
    OK
    -> exit 0

$ py -3 dispatch/PRE-M6/tools/w1_replay.py
    point milestone_confirm hold: []
    point milestone_close M1 hold: ['E_IMPACT_HOLD']
    milestones confirm exit=0
    closure confirm --milestone M1 exit=2
    closure stderr first line=E_IMPACT_HOLD /milestone_close: PRD-0001.rev19__ARCH-0001.rev4 的影响面是 minor：里程碑 M1 受影响，先重新确认再收口
    -> exit 0

$ py -3 -m codist.milestones check        -> exit 0
$ py -3 -m codist.impact check            -> exit 0
```

**残余风险。** `held_pair()` 依赖影响记录历史；没有记录时退回自举对（宁可把一次双侧
升级判成①，也不把单边升级误判成"两侧都升"而多放行收口）。① 只解除确认，不解除收口；
确认后仍需重判或走②/③/④。③ 把"ARCH 回滚（新 revision + rollback_of）"归入单边再升版，
仍要求 level 非 major，没有放宽到"任意新 revision"。

## 2. W2 豁免到期降级为 finding

**改了什么。** `load_exemptions()` 返回 `(active, expired)`；只有 active 参与豁免，过期
条目不生效、路径重新扫描，产出 `E_PORT_EXEMPTION_EXPIRED`（路径指向
`docs/PORTABILITY-EXEMPTIONS.json`，detail 含 path/due）。坏表（JSON/schema/path/reason/
due 格式/日期不存在/重复）仍 `InputError` 退 3。有过期 finding 退 2；输出先打印计数行
`清理 N 处，冻结 M 处`，再逐条打印 finding（不静默）。
`E_PORT_EXEMPTION_EXPIRED` 已登记到 `drawing_codes.py::OTHER_CODES` §9.2 与
`docs/DRAWING-CODES.md` §9.2，带 fix；码表测试已补。

**证据。**

```text
$ py -3 -m unittest tests.test_portability tests.test_drawing_codes_have_fix
    Ran 42 tests in 2.325s
    OK
    -> exit 0

$ py -3 -m codist.portability check --all
    清理 0 处，冻结 72 处
    -> exit 0
```

新测试覆盖：过期 + 真命中同时出现；过期与未过期共存（1 clean / 1 frozen）；过期但路径
干净仍退 2；昨天到期退 2；非法 JSON / 错 schema 退 3；原有 reason/due/path/重复用例保留。

**残余风险。** 计数行在 finding 之前（保住 EP-04 成功出口首行契约）；`date.today()` 仍是
系统时钟，跨日/跨时区只影响相对日期用例；工具不自动删过期条目，续期/删除由 owner 做。

## 3. W3 能力基线迁回

**改了什么。** 8 项以 `claimed_by/due=M5/kind=cli/owner=supervisor` 写进
`docs/capability-baseline.json`（按 `capability` 升序），`frozen_at=2026-11-07`，
`ratchet.total=332`；删除 `M5_DERIVED_CAPABILITIES` 与 `_with_derived_items()`，
`load_baseline()` 只读文件；`_subcommand_present()` 完整短语绑定保留；冻结摘要常量更新为
`f9471175…96e4`。

**证据。**

```text
$ py -3 -m unittest tests.test_capability_claim_binding tests.test_plan_segments tests.test_contract_checklist
    Ran 52 tests in 8.937s
    OK
    -> exit 0

$ py -3 -m unittest tests.test_code_capability_trace
    Ran 18 tests in 9.208s
    OK
    -> exit 0

$ py -3 dispatch/PRE-M6/tools/w3_query.py
frozen_at=2026-11-07 total=332 ratchet={'total': 332}
cli:codist.__main__ -> {'claimed_by': 'AC-128', 'due': 'M5', 'kind': 'cli', 'owner': 'supervisor'}
cli:codist.__main__#init -> {'claimed_by': 'AC-127', 'due': 'M5', 'kind': 'cli', 'owner': 'supervisor'}
cli:codist.next -> {'claimed_by': 'AC-49', 'due': 'M5', 'kind': 'cli', 'owner': 'supervisor'}
cli:codist.next#opt:--preflight -> {'claimed_by': 'AC-126', 'due': 'M5', 'kind': 'cli', 'owner': 'supervisor'}
cli:codist.next#opt:--json -> {'claimed_by': 'AC-126', 'due': 'M5', 'kind': 'cli', 'owner': 'supervisor'}
cli:codist.prd#confirm -> {'claimed_by': 'AC-129', 'due': 'M5', 'kind': 'cli', 'owner': 'supervisor'}
cli:codist.claims#opt:--reset -> {'claimed_by': 'AC-130', 'due': 'M5', 'kind': 'cli', 'owner': 'supervisor'}
cli:codist.impact#prd-candidates -> {'claimed_by': 'AC-131', 'due': 'M5', 'kind': 'cli', 'owner': 'supervisor'}
found=8/8
    -> exit 0

$ py -3 -m codist.prd check prd/PRD-0001.md
    items 10 warn 10 block 0
    -> exit 0
```

棘轮：真实 inventory=332、baseline=332、`unclaimed=0`；注入
`cli:codist.next#check` / `cli:codist.__main__#frobnicate` / `cli:codist.next_extra`
逐条 `E_DELIVERABLE_NO_REQ`（`test_injected_capabilities_each_report_no_req`）。

**残余风险。** `FROZEN_BASELINE_DIGEST` 必须与 8 项一起改（既有冻结摘要设计，测试会暴露
两处 diff）；8 项的 `claimed_by` 依赖 PRD 的 AC 文本，PRD 再升版撤回这些 AC 时要改基线。

## 4. W4 `claims --reset` 确认值可核

**改了什么。** `claims.py` 新增
`OPERATOR_CONFIRM = re.compile(r"^operator@[^:\s]+:\S.*$")`；直接校验原始字符串
（不 `strip()`），不匹配 → `E_CONFIRM_REQUIRED:` / 退 2，且校验发生在 rebuild/save 之前；
合法值照旧重建并在 stdout 回显原值。

**证据。**

```text
$ py -3 -m unittest tests.test_claims_init_reset_gate tests.test_claims_init_merge
    Ran 10 tests in 0.646s
    OK
    -> exit 0
```

测试覆盖：无确认拒绝；`x` / 缺决定号 / 缺理由 / 大小写 / `@` 后空格 / 前导空白 /
`:` 后空格 / 尾随换行全部拒且字节不变；CLI 坏值退 2、首行 `E_CONFIRM_REQUIRED:`；
合法值重建 + stdout 回显。

**残余风险。** 正则只校验"形式"，不证明操作员真的被授权；时间戳里的冒号会被
`[^:\s]+` 在第一个冒号处截断，剩余部分算理由（与派工示例一致）。

## 5. 全量测试与 12 条整轮门禁

**全量**（最终工作树，`PYTHONPATH=src`）：

```text
$ py -3 -m unittest discover -s tests -t .
Ran 2285 tests in 306.976s
OK
-> exit 0
```

基线（HEAD `f9343a0`）静态 `def test_` = **2264**；本轮新增 **21** 条（W1 11、W2 5、
W3 2、W4 3），最终 = **2285**，与 unittest 的 `Ran 2285` 一致。

**12 条门禁**（完整日志 `dispatch/PRE-M6/gates.log`）：

| # | 命令 | 退出码 |
|---|---|---|
| 1 | `py -3 -m codist.prd check prd/PRD-0001.md` | 0 |
| 2 | `py -3 -m codist.arch check arch/ARCH-0001.md` | 0 |
| 3 | `py -3 -m codist.milestones check` | 0 |
| 4 | `py -3 -m codist.plan --check` | 0 |
| 5 | `py -3 -m codist.sources check --prd prd/PRD-0001.md` | 0 |
| 6 | `py -3 -m codist.claims check --prd prd/PRD-0001.md` | 0 |
| 7 | `py -3 -m codist.prd_revision scan` | 0 |
| 8 | `py -3 -m codist.impact check` | 0 |
| 9 | `py -3 -m codist.portability check --all` | 0 |
| 10 | `py -3 -m codist.ledger verify --full` | 0 |
| 11 | `py -3 -m codist.review_debt check` | 0 |
| 12 | `py -3 -m codist.drawing check --stage list drawings/DRW-0015.md` | 0 |

## 6. 范围与受保护对象

```text
$ git diff --stat
 17 files changed, 645 insertions(+), 258 deletions(-)
（另：?? dispatch/PRE-M6/、?? tests/test_milestone_hold.py）

$ git diff --exit-code -- prd arch drawings ledger reviews reqdiscuss
    -> exit 0

$ sha256(reqdiscuss/codist/claims.json)
    875a35f4569fa0e6b762758e4111e0c92cbe62457e6e6a873f71cba22214b457
（与开工前一致）

$ (Get-Content ledger/current.jsonl | Measure-Object -Line).Lines
    189
```

未改 `docs/TODO.md`、`docs/PROGRESS.md`、`pyproject.toml`、任何 AC 正文；未写 Git。

## 7. 预存在的测试漂移（已修，附复现）

开工基线声称 2264 tests / OK，但 HEAD 上有 **3 条**用例已经因 M5 收口后的真实根状态
漂移而红。本轮施工者用 `git archive HEAD` 到临时目录复现：

- `tests/test_next_stage.py::test_ready_task_respects_depends_on`：真实根已推进到 M6
  （drawing），不再能提供 M5 派工事实；
- `tests/test_next_stage.py::test_real_root_reports_dispatch_and_names_current_task`：
  真实根阶段已是 `drawing`/M6；
- `tests/test_contract_e2e.py::test_milestone_not_ready_is_rejected`：`unready_milestone()`
  找不到"前置未收口"的里程碑（M5 已收口、M6 前置已收口）。

修法只钉当前事实，不降低判据：

1. `test_ready_task_respects_depends_on` 改用 **DRW-0015 真实任务图的合成事实**
   （T01 accepted → 只放行 T04，T02/T03 仍被 `depends_on` 拦住）；
2. 真实根用例改名为 `test_real_root_reports_the_next_milestone_as_drawing`，断言
   `drawing` + M6 + `blocked_by` 非空；
3. `test_contract_e2e` 的负例改为**最新已收口里程碑**（M5），仍断言退 2、
   `E_MILESTONE_NOT_READY` 且消息含里程碑名；`drawing.py` 只在冻结消息前补里程碑对象，
   没有改变门禁。

## 8. codex 只读评审

| 轮 | 输入 | 结论 | 处置 |
|---|---|---|---|
| round1 | `dispatch/PRE-M6/codex-task.md` | `P0=0 P1=2 P2=3` | P1-1 ②借回滚通道放行坏记录 / P1-2 ③参照固定自举对；P2-3/4/5 已全部修 |
| round2 | `dispatch/PRE-M6/codex-task-r2.md` | **`P0=0 P1=0 P2=0`，可交付** | 30 项只读定向测试全过；内存探针复核两个 P1 修复 |

收据：`dispatch/PRE-M6/codex-r1.md`、`dispatch/PRE-M6/codex-r2.md`。

命令形态（prompt 从 stdin 进，结论用 `-o` 落盘）：

```text
Get-Content -Raw dispatch/PRE-M6/codex-task.md   | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/PRE-M6/codex-r1.md -
Get-Content -Raw dispatch/PRE-M6/codex-task-r2.md | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/PRE-M6/codex-r2.md -
```

两次 `codex exec` 均退出 0。round1 的原始 `-o` 文件是 Windows 控制台码页写出的乱码；
`codex-r1.md` / `codex-r2.md` 已按同一份结论原文重写为 UTF-8（没有改一条结论）。

## 9. 收据索引

- `dispatch/PRE-M6/receipts/W1.md`、`W2.md`、`W3.md`、`W4.md`
- `dispatch/PRE-M6/receipts/commands.log`（10 条 W1–W4 验收，全部 exit 0）
- `dispatch/PRE-M6/gates.log`（12 条门禁，全部 exit 0）
- `dispatch/PRE-M6/full-suite.log`（`Ran 2285 tests ... OK`）
- `dispatch/PRE-M6/tools/w1_replay.py`、`w3_query.py`、`run_evidence.py`
- `dispatch/PRE-M6/codex-task.md`、`codex-task-r2.md`、`codex-r1.md`、`codex-r2.md`

## 10. 本轮不清（承接 `scope.md`，不新增）

依赖 PRD 升版 / 评审裁决 / 大工程的账仍按 `scope.md` §2 留给 M6 或更后：六处 AC 收紧、
17 条评审债与评审机器化、L1 条款级锚点、28 类事件 payload 形状、分段轮转归档、
skill 五片/规则块模板/DSH 接入、`prd confirm` 辅助与 `register --json`、DRW-0002 T11 文案、
`DRAWING.draft.md` 样例、旧图整仓 discover、`arch check` 接 drivers/ADR/棘轮、
M1–M3 的 `event_digest_matches:false`。本轮没有顺手改这些。
