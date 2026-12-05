# PRE-M6 清账轮 · 只读复核（codex task）

你是只读评审。仓库根 `F:\codist`，HEAD 基线 `f9343a0`。本轮是 **PRE-M6 清账轮**：
把 4 项“现在就能清”的账清掉，每项都要有可复跑证据；**不写账本、不注册图纸、不写 Git、
不跑 closure**。请逐条给 **P0 / P1 / P2** 与**具体文件:行 / 命令 / 结果**依据；P2 也写清
是否阻塞。不要改任何文件。

## 0. 允许改的路径（只应出现这些）

`src/codist/**`、`tests/**`、`docs/capability-baseline.json`、`docs/DRAWING-CODES.md`、
`dispatch/PRE-M6/**`。

禁止：`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`reqdiscuss/**`、
`docs/TODO.md`、`docs/PROGRESS.md`、`pyproject.toml`。特别核：

- `reqdiscuss/codist/claims.json` sha256 必须仍是
  `875a35f4569fa0e6b762758e4111e0c92cbe62457e6e6a873f71cba22214b457`；
- `git diff --exit-code -- prd arch drawings ledger reviews reqdiscuss` 必须退 0；
- `ledger/current.jsonl` 仍 189 行。

只读命令可用：`git status --porcelain`、`git diff --stat`、`git diff -- <file>`、
`py -3 -m codist.* check ...`、`py -3 -m unittest tests.<module>`、只读 `py -3 -c`。
禁止 `unittest discover`（太慢）与任何写 `tests/fixtures/**` / `dispatch/**` 的命令。

## W1 影响面 hold 自锁（`src/codist/arch_impact.py`）

要的语义：

1. `minor` 在 `milestone_confirm` 点**不再**因 `affected.milestones` 挡；`major` 仍挡；
2. 同一状态带受影响里程碑去 `milestone_close` 必须仍挡 `E_IMPACT_HOLD`；
3. `impact status` 的通道可用性与 `check_hold` **同源**：一个判定函数派生两处；
4. 四条通道（① 新 PRD+新 ARCH ② PRD 回滚/revert_of ③ 单边再升版/ARCH 回滚 ④ grant）
   都有正反例。

请核：

- `evaluate_state` / `_channel_table` / `_point_hold` 是否真的是 `check_hold` 与
  `channel_states`/`status` 的唯一判据；有没有第二套规则偷偷放行；
- `milestone_confirm` 是否在 `level=minor` 下无条件放行；`milestone_close` 是否仍按
  `affected.milestones` 挡；
- 通道 ① 是否只解除确认、没有顺手解除收口；②/③ 是否真的四个点全放行；
- `tests/test_milestone_hold.py` 的主场景是否真的调用了 `milestones.main(["confirm"...])`
  与 `closure.main(["confirm"...])`，而不是只调纯函数；
- `dispatch/PRE-M6/tools/w1_replay.py` 的输出是否与收据一致；
- 有没有通过“把 affected.milestones 清空”或跳过校验来变绿。

## W2 豁免到期降级为 finding（`src/codist/portability.py`）

要的语义：

1. 过期豁免不让整张表不可用：该条目不生效、被豁免路径重新扫描，并产出
   `E_PORT_EXEMPTION_EXPIRED`（指向 `docs/PORTABILITY-EXEMPTIONS.json`，detail 含 path/due）；
2. 表结构坏（JSON/schema/path/reason/due 格式/重复）仍退 3；
3. 码在 `docs/DRAWING-CODES.md` §9.2 与 `src/codist/drawing_codes.py` 的 `OTHER_CODES`
   同处登记并带 fix；有“每个码都要有 fix”的测试已补；
4. 有过期豁免时退 2（与其余命中一致），不许静默。

请核：

- `load_exemptions` 过期条目是否只返回、不应用；`check` 是否把过期 finding 计入退出码；
- 坏表分支是否仍抛 `InputError`（退 3）；
- `tests/test_portability.py` 是否覆盖“过期 + 真命中同时出现”“未过期仍冻结”“坏表各退 3”；
- 输出首行契约是否仍为 `清理 N 处，冻结 M 处`（`tests/test_contract_e2e.py` 的
  `EP-04` 断言不能被改松）；
- 真实仓库 `py -3 -m codist.portability check --all` 是否仍退 0。

## W3 能力基线迁回（`docs/capability-baseline.json` + `src/codist/checklist.py`）

要的语义：

1. 8 项原样写进基线 `items`（`claimed_by` 按派工文；`due=M5`、`kind=cli`、
   `owner=supervisor`），按 `capability` 升序；`frozen_at` 改 `2026-11-07`；
2. 删掉 `M5_DERIVED_CAPABILITIES` 与 `_with_derived_items()`，`load_baseline()` 只读文件；
3. 棘轮不变松：真实清单（332 项）`unclaimed_capabilities` 仍 0；凭空注入
   `cli:codist.next#check` / `cli:codist.__main__#frobnicate` / `cli:codist.next_extra`
   仍逐条 `E_DELIVERABLE_NO_REQ`；
4. 保留 `_subcommand_present()` 短语绑定，不许回退成单词匹配。

请核：

- 基线 332 项与 `enumerate_inventory()` 是否逐条相等；8 项的 `claimed_by` 是否与
  `dispatch/PRE-M6/prompt.md` 一致；
- `test_code_capability_trace.py` 的 `FROZEN_BASELINE_DIGEST` 是否与文件内容一致
  （允许更新，但必须与 `content_hash(items)` 相等）；
- `test_capability_claim_binding.py` 的两条新测试是否真用 mock 注入，而不是把真实清单
  改小；
- `_subcommand_present` 是否仍是完整命令短语。

## W4 `claims --reset` 确认值可核（`src/codist/claims.py`）

要的语义：

1. 确认值必须匹配 `^operator@[^:\s]+:\S.*$`（仓库既有 `operator@<时间或决定号>:<理由>`）；
2. 不匹配 → 退 2，stderr 首行 `E_CONFIRM_REQUIRED:`，`claims.json` 字节不变；
3. 匹配 → 照旧重建，stdout 回显确认值；
4. 现有三条测试按新口径调整，另加“格式不对必须拒”的反例。

请核：

- 正则是否与派工文一致；空白串、缺理由、缺决定号是否都拒；
- 校验是否发生在 `rebuild`/写盘之前（拒收时字节不变）；
- `tests/test_claims_init_reset_gate.py` 是否仍有“无确认拒绝”“坏格式拒绝”
  “有效确认重建”“stdout 回显”。

## 反作弊（逐条复核）

- 不许用 `--no-strict` / `--fail-on` / skip / 宽松断言把红变绿；
- 不许改测试去迁就实现：W1 的 `minor+affected.milestones → confirm 通过、close 仍拒`
  主场景必须仍在；W2 不许让过期豁免静默；W3 不许删棘轮测试；
- 本轮的测试改动只允许三类：(a) 语义确实变了（W1 confirm、W2 退 2、W4 格式），
  (b) 基线冻结摘要随 8 项迁回更新，(c) 读真实根/真实账本的夹具因 M5 收口而漂移。
  对 (c) 请特别核：`tests/test_next_stage.py` 的 `test_ready_task_respects_depends_on`
  与 `test_real_root_reports_the_next_milestone_as_drawing`、`tests/test_contract_e2e.py`
  的 `frozen_milestone` 是否只是把夹具钉到当前事实，而不是降低判据。

## 输出格式

```text
P0=n P1=n P2=n
[P0/P1/P2] 判据N：<一句话>
  依据：<文件:行 / 命令 / 结果>
  处置：<需要改什么；P2 可写“不阻塞”>
...
结论：<可交付 / 需修>
```

若某项没有问题，也要逐判据写“无 P0/P1/P2”并给核对方式。不要泛泛而谈“看起来没问题”。
