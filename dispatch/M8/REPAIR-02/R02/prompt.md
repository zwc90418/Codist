# REPAIR-02/R02：能力基线补齐 31 条（428 → 459）

<!-- preflight: task=REPAIR-02/R02 order=dispatch/M8/REPAIR-02/R02/order.json stage=build write=docs/capability-baseline.json,tests/test_capability_claim_binding.py,tests/test_code_capability_trace.py,docs/PROGRESS.md -->

你是 `F:\codist`（施工链工具仓）的施工 worker。本单只做一件事：把 M8 新增的 **31 条公共能力**逐条登记进冻结基线，让 `REQ-63` 能力棘轮对当前仓库回到 0 缺口。**不改 `src/**` 一个字节。**

## 0. 硬规矩

1. **只写** write 集四个路径；`src/**`、`prd/**`、`arch/**`、`ledger/**`、`drawings/**`、`reviews/**` 一律不写。
2. **不写 Git**（不 `add`/`commit`/`checkout`/`stash`）。
3. **不跑全量 `unittest discover`**（约 21 分钟）。
4. **红线**：`claimed_by` 只许用下面映射表里给出的值，**不许自创 REQ/AC 号**，也不许用"泛词 REQ"替换。若你认为某行映射不成立，**停**，写 `propose-r1.md` 说明，不要自行换号。
5. 条目字段固定：`owner="supervisor"`、`due="M8"`、`kind` 按能力前缀（`code:` → `code`，其余 → `cli`）。

## 1. 现状

- `docs/capability-baseline.json`：428 条，`ratchet.total=428`，items 按 `capability` 升序，每项一行 JSON。
- `codist.checklist.enumerate_inventory(ROOT)`：459 条。
- 差的 31 条见第 2 节。两条测试因此红：
  - `tests.test_capability_claim_binding.MigratedBaselineRatchetTest.test_real_inventory_of_393_has_no_unclaimed_capability`（断言 428）
  - `tests.test_code_capability_trace.BaselineMatchesEnumerationTest.test_baseline_is_exactly_the_current_inventory`（集合相等）
  - 以及 `test_real_claims_leave_the_frozen_baseline_green` / `test_new_code_without_a_real_claim_is_rejected` / `test_real_req_claim_makes_a_removed_baseline_item_pass` / `test_injected_capabilities_each_report_no_req` 共 6 条同一根因。

## 2. 映射表（31 条，逐条照抄）

| capability | claimed_by | 依据（PRD rev37 原句片段） |
|---|---|---|
| `cli:codist.config` | `REQ-167` | 「codist config 读/写/校验/连通探针；project 缺省 current→项目根」 |
| `cli:codist.config#opt:--project` | `REQ-167` | 同上（`project 缺省 current→项目根`） |
| `cli:codist.config#opt:--root` | `REQ-167` | 同上（项目根 `.codist/agents.json` 覆写） |
| `cli:codist.config#opt:--scope` | `REQ-167` | 「评审/worker 共用 AC-193 字段，缺省继承顶层 defaults」→ global/project 两级 |
| `cli:codist.config#opt:--review` | `REQ-167` | 同上（评审组字段） |
| `cli:codist.config#opt:--worker` | `REQ-167` | 同上（`worker/<type>.json` 只读兼容） |
| `cli:codist.doctor#opt:--worker-cards` | `REQ-166` | 「worker/<type>.md 改为 ≤60 行作战卡…doctor 只对 worker/*.md 用 60…」 |
| `cli:codist.drawing#opt:--ack-drop-accepted` | `REQ-34` | 「已受理的任务永久冻结…否则报 E_REVISION_DROPS_ACCEPTED」+ 确认清单后 `--ack-drop-accepted` |
| `cli:codist.ledger#view` | `REQ-164` | 「ledger view --tier 1\|2 只读投影」 |
| `cli:codist.ledger#opt:--tier` | `REQ-164` | 同上 |
| `cli:codist.next#opt:--prompt-file` | `AC-126` | 「阶段预检一次列全该阶段还缺的制品」（见 §5 欠账） |
| `cli:codist.review#opt:--blast` | `REQ-12` | 「break（全 diff、邻近调用方、非空 undeclared）」→ `review check --blast` 核对未声明改动覆盖 |
| `cli:codist.review#opt:--prior-review` | `REQ-142` | 「后续 rev=k/delta；input.materials 绑同派发同任务上份落盘 prior_report」 |
| `cli:codist.review#opt:--self-review-round` | `REQ-142` | 「按配置 N 轮未过或 argue/propose 即封存」→ 轮次由调用方注入 |
| `cli:codist.review#opt:--task` | `REQ-159` | 「`--task` 仅便捷定位同一清单，不形成另一签名」 |
| `cli:codist.review#opt:--view` | `REQ-17` | 「人类可读 review.md 只由校验器按报告确定性派生」 |
| `cli:codist.scaffold#skeleton` | `REQ-166` | 「派发前由权威 schema 生成合法 .skeleton 骨架」 |
| `cli:codist.scaffold#opt:--drawing` | `REQ-166` | 同上（骨架取上游图纸作机器块） |
| `cli:codist.scaffold#opt:--out` | `REQ-166` | 同上（待新建 `.skeleton` 文件） |
| `cli:codist.scaffold#opt:--root` | `REQ-166` | 同上（读派发路由与已注册 PRD/ARCH） |
| `cli:codist.worker` | `REQ-160` | 「codist.worker run/status/watch」 |
| `cli:codist.worker#run` | `REQ-160` | 同上 |
| `cli:codist.worker#status` | `REQ-160` | 同上 |
| `cli:codist.worker#watch` | `REQ-160` | 同上 |
| `cli:codist.worker#opt:--once` | `REQ-160` | 同上（run 一次即退） |
| `cli:codist.worker#opt:--root` | `REQ-160` | 同上 |
| `cli:codist.worker#opt:--run-dir` | `REQ-163` | 「run/inbox/<run_id>.done.json」终态落盘目录 |
| `code:E_AMEND_DROPS_ACCEPTED` | `REQ-34` | 同 drawing `--ack-drop-accepted` 行 |
| `code:E_PREFLIGHT_HEADER_MISSING` | `AC-126` | 「阶段预检」派工前置（见 §5 欠账） |
| `code:E_PREFLIGHT_TEST_MISSING` | `AC-126` | 同上 |
| `code:E_PREFLIGHT_WRITE_UNAUTHORIZED` | `AC-126` | 同上 |

31 行，一行不能少、不能多。

## 3. 改法

1. `docs/capability-baseline.json`：把 31 条按 `capability` **升序**插进 `items`（每项一行，字段顺序与现有一致：`capability`/`claimed_by`/`due`/`kind`/`owner` 按字母序）；`ratchet.total` 改 **459**；`frozen_at` 改 `"2026-11-24"`。
2. 计算新冻结摘要并写进 `tests/test_code_capability_trace.py` 的 `FROZEN_BASELINE_DIGEST`：
   `py -X utf8 -c "import json;from codist.canonical import content_hash;print(content_hash(json.load(open('docs/capability-baseline.json',encoding='utf-8'))['items']))"`
3. `tests/test_capability_claim_binding.py`：两处 `428` 改 `459`（`len(inventory)` 与 `len(baseline)`），并在注释块末尾补一行说明「M8 收口：+31 条（config/worker/ledger view/scaffold skeleton/review delta 开关/preflight 码），基线 428→459，摘要同步」。
4. `tests/test_code_capability_trace.py` 顶部 docstring 里「PRD rev17」是历史措辞，**不要改**（不属于本单）。
5. 跑 `py -X utf8 -m codist.plan --check`；若 stale，跑 `--write`（只让它写 `docs/PROGRESS.md`）后再 check。

## 4. 证据（追加到 `dispatch/M8/REPAIR-02/R02/evidence.log`）

```
py -X utf8 -m unittest tests.test_capability_claim_binding tests.test_code_capability_trace -v
py -X utf8 -m codist.claims check
py -X utf8 -m codist.plan --check
py -X utf8 dispatch/M8/tools/run_gates.py
```

`run_gates.py` 的 12 行必须全部 `exit=0`，把最后 12 行原样贴进报告。

## 5. 必须写进报告「风险与欠账」的一条（不许省略）

`cli:codist.next#opt:--prompt-file` 与 `code:E_PREFLIGHT_*` 三条**在 PRD rev37 里没有专属 REQ**：它们是 M8 修补单 F05（派工前置 preflight）引入的，PRD 只在 AC-126 有"阶段预检"的泛口径。本单按 AC-126 记账，属于**有据可查但口径偏宽**的认领。下一版 PRD 必须补一条"派工前置预检"的 REQ，或退役该门；在那之前这 4 条是显式欠账，不得当成"已被 REQ 覆盖"。

## 6. 自评审（落盘后再写回执）

```
codex exec --skip-git-repo-check -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/M8/REPAIR-02/R02/review-r1.md -
```

评审提示必须覆盖：① 31 条是否与映射表逐条一致、有没有多/少/改号；② 每条 `claimed_by` 是否能在 PRD rev37 的 REQ/AC 里解析（含 acceptance 链接覆盖）；③ `ratchet.total`、`frozen_at`、`FROZEN_BASELINE_DIGEST`、测试里两处 459 是否四处同步；④ 有没有碰 `src/**`。P0/P1 修后复审到 pass。

## 7. 回执 `dispatch/M8/REPAIR-02/R02/report.md`

```
## 结论
## 改动
（四个文件各改了什么；附 baseline 新总数与摘要）
## 证据
（命令 + exit + 12 行门禁）
## 自评审
（轮次 / P0 P1 P2 / 结论 / 修了什么）
## 风险与欠账
（§5 那条必须原样在，可补充其它；没有其它就写「无」）
```
