# PRE-M6 清账轮 · 施工任务书

你是本轮施工会话。目标：**把 4 项"现在就能清"的账清掉**，每项都留可复跑证据。
本轮**没有图纸**（清账轮，先例见 `dispatch/PRE-M4/`）：没有 AC 认领、不注册图纸、不写账本事件。

## 0 基线（只读，不得改写）

- HEAD `f9343a0`；账本 **189** 条（`milestone.closed` seq189 = M5 收口）；M5 已闭合。
- 全量 `py -3 -m unittest discover -s tests -t .` → **2264 tests / OK / 无 skip**。
- 12 条整轮门禁全 0；`drawing check --stage list drawings/DRW-0015.md`（严格）0；14 张图 list 门全 0。
- `reqdiscuss/codist/claims.json` sha256 = `875a35f4569fa0e6b762758e4111e0c92cbe62457e6e6a873f71cba22214b457`（本轮**必须不变**）。
- 解释器 `py -3`；`$env:PYTHONPATH = <repo>\src`；仓库根 `F:\codist`。

## 1 允许改与禁止碰

**允许**：`src/codist/**`、`tests/**`、`docs/capability-baseline.json`、`docs/DRAWING-CODES.md`、
`dispatch/PRE-M6/**`。

**禁止**：`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`reqdiscuss/**`、
`docs/TODO.md`、`docs/PROGRESS.md`、`pyproject.toml`。不改任何 AC 正文，不注册任何东西，
不写账本、不做 `git add/commit/checkout/stash`。

## 2 四项工作（每项都要收据 `dispatch/PRE-M6/receipts/W<n>.md`，含逐字命令与实际退出码）

### W1 影响面 hold 自锁

现状（`src/codist/arch_impact.py::check_hold`）：`level=minor` 且 `point=milestone_confirm` 时，
只要记录里 `affected.milestones` 非空就返回 `E_IMPACT_HOLD`。于是"改了 PRD/ARCH 需要重确认里程碑"
这件事被它自己挡住，任何 minor 改动都无法重确认。

要的语义：

1. `minor` 在 **`milestone_confirm`** 点**不再**因 `affected.milestones` 挡——确认里程碑是对新
   `(prd, arch)` 对的合法响应；`major` 行为不变（仍挡）。
2. 同一状态下带受影响的里程碑去**收口**（`milestone_close` 点，`milestone` ∈ affected.milestones）
   必须**仍然**挡 `E_IMPACT_HOLD`。
3. `codist.impact status` 显示的通道可用性必须与 `check_hold` **同源**：凡 `status` 说"可用"的通道，
   对应点的 `check_hold` 不得再挡；凡 `status` 说"不可用"的，也不得偷偷放行。用一个判定函数派生两处，
   不要各写一套规则。
4. 四条通道（① 新 PRD+新 ARCH 重标注 ② PRD 回滚/revert_of ③ ARCH 回滚 ④ 操作员 grant/override）
   都要有"能用/不能用"的正反例测试；至少覆盖"`minor` + affected.milestones 非空 → confirm 通过、
   close 仍拒"这一主场景。

验收（必须逐条真跑并记退出码）：

- `py -3 -m unittest tests.test_milestones tests.test_arch_impact tests.test_milestone_hold` （若测试
  文件名不同，按实际存在的跑，并在收据里列出你跑了哪些）
- 新夹具/回放：`minor` 记录 + affected.milestones 含目标里程碑 → `milestones confirm` 退 **0**；
  同状态 `closure confirm --milestone <该里程碑>` 退 **2** 且首行为 `E_IMPACT_HOLD`。
- `py -3 -m codist.milestones check` 退 0；`py -3 -m codist.impact check` 退 0。

### W2 豁免到期降级为 finding

现状（`src/codist/portability.py::load_exemptions`）：任何 `due` 早于今天的条目直接
`raise InputError("exemption <path> expired on <due>")` → CLI 退 3，报"输入不可用"。

要的语义：

1. 过期豁免**不再**让整张表不可用：该条目不生效（被它豁免的路径重新参与扫描、真命中照常报），
   并产出 finding `E_PORT_EXEMPTION_EXPIRED`（指向 `docs/PORTABILITY-EXEMPTIONS.json`，detail 写明
   该条目路径与 `due`，fix 写"续期或删除该豁免"）。
2. 表本身坏掉仍是输入错误、仍退 3：JSON 非法、schema 不符、`path` 非法、`reason` 空、
   `due` 不是 `YYYY-MM-DD`。
3. `E_PORT_EXEMPTION_EXPIRED` 要在 `docs/DRAWING-CODES.md` 的 portability 码表段落登记（与
   `E_PORT_PATH` / `E_PORT_HOSTNAME` / `E_PORT_SECRET` 同一处，写 fix）。若仓库里有"每个码都要有
   fix"的测试，把它一起补上。
4. 退出码口径：有 finding（含过期豁免）→ 与其余 portability 命中一致（现为 **2**）；只有输入错误
   才是 3。**不要**让过期豁免静默（不能"看不见"）。

验收：

- 新测试：过期豁免 → 退 2 且输出含 `E_PORT_EXEMPTION_EXPIRED`，且被它豁免的路径的真命中同时出现；
  未过期豁免仍生效（命中被计入 frozen）；坏表四种情形各退 3。
- `py -3 -m unittest tests.test_portability` 退 0；真实仓库 `py -3 -m codist.portability check --all`
  仍退 0（当前 9 条豁免都续期到 2027-06-30）。

### W3 能力基线迁回 `docs/capability-baseline.json`

现状：`src/codist/checklist.py` 有 `M5_DERIVED_CAPABILITIES`（8 项）与 `_with_derived_items()`，
在冻结快照之外运行时追加条目。M5 督导裁定"M5 接受、M6 迁回"。

要做：

1. 把 8 项**原样**写进 `docs/capability-baseline.json` 的 `items`（按 `capability` 升序插入），
   字段与既有条目一致：`capability`/`claimed_by`/`due`（`M5`）/`kind`（`cli`）/`owner`
   （`supervisor`）。`claimed_by` 逐项照抄现有清单：
   `cli:codist.__main__`→AC-128、`cli:codist.__main__#init`→AC-127、`cli:codist.next`→AC-49、
   `cli:codist.next#opt:--preflight`→AC-126、`cli:codist.next#opt:--json`→AC-126、
   `cli:codist.prd#confirm`→AC-129、`cli:codist.claims#opt:--reset`→AC-130、
   `cli:codist.impact#prd-candidates`→AC-131。
2. `frozen_at` 从 `2026-11-06` 改成 `2026-11-07`。
3. 删掉 `M5_DERIVED_CAPABILITIES` 与 `_with_derived_items()`，`load_baseline()` 回到"只读文件"。
4. **棘轮不能变松**：`unclaimed_capabilities` 对真实清单（332 项）仍报 **0** 条；凭空注入
   `cli:codist.next#check` / `cli:codist.__main__#frobnicate` / `cli:codist.next_extra` 仍逐条报
   `E_DELIVERABLE_NO_REQ`。把这两条写成测试（可 mock `enumerate_inventory`）。
5. 保留 M5 的 `_subcommand_present()` 短语绑定加固，不要回退成单词匹配。

验收：

- `py -3 -m unittest tests.test_capability_claim_binding tests.test_plan_segments tests.test_contract_checklist`
  退 0（按实际存在的文件名跑）。
- `py -3 -m codist.prd check prd/PRD-0001.md` 退 0，且 warning 数仍为 **10**（不许多也不许少）。
- 基线文件里 8 项可被 `py -3 -c "..."` 逐个查出来（收据贴命令与输出）。

### W4 `claims --reset` 的确认值可核

现状：`--reset <confirm>` 只要非空就重建。

要的语义：确认值必须匹配仓库既有的操作员授权形式 `operator@<时间或决定号>:<理由>`，
即正则 `^operator@[^:\s]+:\S.*$`（示例：`operator@2026-11-07:choose-A`、
`operator@2026-11-03T16:37+08:00:authorize-DRW-0005-rev4`）。

- 不匹配 → 退 **2**，stderr 首行 `E_CONFIRM_REQUIRED:`（沿用现码，不新增码），claims.json 字节不变。
- 匹配 → 照旧重建，并在 stdout 里回显该确认值（留痕）。
- 现有 `test_claims_init_reset_gate.py` 三条按新口径调整，另加"格式不对必须拒"的反例。

验收：`py -3 -m unittest tests.test_claims_init_reset_gate tests.test_claims_init_merge` 退 0。

## 3 收口要求（缺一不可）

1. 全量 `py -3 -m unittest discover -s tests -t .` → 退 0、无 skip；记录 `Ran N tests` 与耗时。
2. 12 条整轮门禁（`prd check prd/PRD-0001.md`、`arch check arch/ARCH-0001.md`、`milestones check`、
   `plan --check`、`sources check --prd prd/PRD-0001.md`、`claims check --prd prd/PRD-0001.md`、
   `prd_revision scan`、`impact check`、`portability check --all`、`ledger verify --full`、
   `review_debt check`、`drawing check --stage list drawings/DRW-0015.md`）全部退 0，逐条贴退出码。
3. `git diff --stat` 只含允许路径；`git diff --exit-code -- prd arch drawings ledger reviews reqdiscuss`
   退 0；`claims.json` sha256 仍为 `875a35f4…`（前后都贴）。
4. codex 评审（`codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist`），
   把 prompt 用 `-` 从 stdin 传入、`-o dispatch/PRE-M6/codex-r<n>.md` 落盘；**P0=0 / P1=0** 才算完，
   P2 允许但不许隐瞒。至少两轮（第一轮修完再复核）。
5. `dispatch/PRE-M6/report.md`：四项各自的"改了什么/证据/残余风险"，以及 `DONE.md` 一句话结论。

## 4 反作弊（督导会逐条复核）

- 不许用 `--no-strict`、`--fail-on`、skip、宽松断言把红变绿；不许改测试去迁就实现。
- W1 不许用"把 affected.milestones 清空"绕过；W3 不许用"删棘轮测试"绕过；W2 不许让过期豁免静默。
- 收据里的每个退出码都要能在日志里找到对应命令；报告里的数字必须与日志一致。
- 若某条做不到，停下来写 `dispatch/PRE-M6/blocked.md`，说清卡在哪个对象的哪条规则——**不许改口径凑绿**。
