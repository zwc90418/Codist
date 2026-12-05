# M10A 到期债逐笔对账（REQ-197 / AC-223）

这是收口前置的操作说明，不是债表、授权或清偿记录。**督导必须在实际收口当天先跑**：

```powershell
py -X utf8 -B -m codist.closure_debt --root . --milestone M10A --now <实际收口日：YYYY-MM-DD>
```

退出 0 且 `ok=true` 才能继续收口。`prd_check_exit` 是真实 `prd check --now` 的退出码，不能被逐笔凭证覆盖；`tables` 分别列原表计数，`urgent` 与 `dispositions` 分开标明清偿、豁免、裁决或阻塞。急债的 `disposition_status` 只说明另件已核验，未获授权时该债的 `status` 和总出口仍阻断。工具不改文件、不写账本、不注册、不重跑占位；施工期另外运行图纸 list 门和 `arch check`。

## 原表与单笔标识

标识为 **仓内 POSIX 相对路径 + `#` + 紧凑 JSON 数组**；原状来自不可替换的 Git 对象 `9564fd399e6f770b59c4161051bd6eb611811ca0`，缺对象则拒绝，不能用当日活表重冻。普通日期到收口日（含当天）须核；ARCH 例外复用双锚规则，棘轮无 `due` 的行仅是规模基线。更改旧行 `due`（包括删掉 `due`）不算处置，即使改成未来；有 `due` 的债行从现表移除仍须出示凭证。以下以原表而非本文为权威：

到期判定先要有校验通过的收口账本与当日可见的历史基准：`milestone.closed`（M9）和 `arch.registered`（`ARCH-0001`）。没有整本账、链不合法、或缺基准时，报告缺项并退出 2，不把未知当未到期。其他未收口的里程碑仍按其硬日期和本次收口锚判定。

| 原表 | 标识数组；口径 |
|---|---|
| `docs/prd-contract-baseline.json` | `[ac_id, rule]`；按 PRD pin 和真实的指定日检查，四笔急债另列。 |
| `arch/layers-allowlist.json`、`arch/clock-allowlist.json`、`arch/ratchet.json` | 分别是 `[from,to]`、`[path,line]`、`[path_key]`；三表都必须存在，空表不等于缺表。 |
| `docs/capability-baseline.json` | `[capability]`；历史里程碑标记是能力入基线的归属，不作日历欠款；核 22 条日历项及本次 M10/M10A 锚。 |
| `drawings/RUN-DEBT.json`、`dispatch/M1/manual.jsonl` | 分别是 `[drawing,rev,task,run,cmd]` 和 `[ac_id]`；前者逐条继承表头 `due`，后者含仍 open 的 AC-02，均保留原证据引用。 |
| `reviews/REVIEW-DEBT.json` | `[kind,id,rev]`；冻结提交中的 46 条历史占位只比整行原状、验日期格式，永远是未独立评审。之后追加的占位不继承 REQ-187 豁免。 |

## 四笔急债：顺延与清偿分开

原 `2026-11-30`、冻结表 `2026-12-31`。原口径：`reqdiscuss/codist/2026-11-29-m10-release.md` §16/Q5，以及契约基线各行 `reason`。共同讨论授权解释历史变更，不替代可复核的单笔授权；本文没有代签。

| 单笔 | 独立授权、理由与目标 | 收口所需另一份凭证 |
|---|---|---|
| AC-40 / manual_fields | AC-40 自己的授权与理由；M10 | AC-40 清偿原证或独立 REQ-185 豁免 |
| AC-43 / manual_fields | AC-43 自己的授权与理由；M10 | AC-43 清偿原证或独立 REQ-185 豁免 |
| AC-46 / manual_fields | AC-46 自己的授权与理由；M10 | AC-46 清偿原证或独立 REQ-185 豁免 |
| AC-47 / manual_fields | AC-47 自己的授权与理由；M10 | AC-47 清偿原证或独立 REQ-185 豁免 |

## 督导提交的前件

`docs/closure/debt-dispositions/M10A.json` 是**引用索引**：键为单笔标识，值为 `disposition` 引用，四笔还各需一个不同的 `authorization` 引用。引用均为 `{"path":"仓内相对路径","sha256":"文件原始字节的 SHA-256"}`；禁止引用仓外或用一份授权/账本事件代偿多笔。索引和哈希只能证明引用了哪些字节，不能证明谁签发、谁受理或命令跑过。

- `authorization`：`codist/debt-extension@1` 绑定 `debt`、冻结行 `debt_sha256`、`reason`、`target_milestone=M10`、`from_due` 与 `due`。在有权操作员的签发尚无合法账本事件可核时，四笔一律阻断；不认自填 `by`、通用 override 或复制的 Q5。
- `disposition`：`codist/debt-disposition@1` 绑定 `debt`、`debt_sha256`、`kind` 与 `evidence` 引用（`waived`/`adjudicated` 另须独立 `event_seq`，不得复用）。行哈希钉现行债，已移除的行钉冻结原状；使用 UTF-8 JSON（对象键排序、无分隔空格、不转义 Unicode）。急债另列签发应绑定的 `original_sha256`。
- `cleared`：**先绑定，再执行**；不再把 `task.accepted`/`review.received` 或自报收据当作清偿判决。索引、行哈希与 `codist/debt-clearance@1` 收据及 `source` 原件仍查（缺件、篡改或原件与成功结论矛盾即拒），但仅作为待核主张：
  - **PRD 契约债**（当前版本唯一可交付的现场正例）：保留指定日真实 `prd check`，并要求该债已移出现行基线；从与账本最新 `prd.registered` 及现行基线 pin 相符的同一份 PRD 正本中唯一定位受需求引用的该 AC，校验其验收形态后直接调用既有只读规则 `closure_model.case_and_manual_policy`，确认该缺陷确已消失。AC 消失、只修隔壁 AC、只删基线行或未注册新 PRD 均拒。
  - **逐笔命令债（`run_debt`）**：先从账本最新已注册图纸正本的 `(task, run)` 绑定命令与期望退出码，拒绝空洞命令（`--help` / `-h` / `--version` / 裸模块等）及仍留在现行 `RUN-DEBT.json` 的条目，绝不从处置或收据 JSON 取可执行命令；对合法绑定的非空洞命令，在同一调用内执行 `closure._run_command(run, root, state)`，核实真实 `actual_exit`、未超时、未 `self_skipped`、无隔离违规且断言未受损，并把债键、制品 pin、命令、日期、退出码与输出摘要写入 stdout 报告。
  - **其余债表**（`layers`/`clock`/`ratchet`/`capability`/`manual`/`review`）：本版无独立的逐笔非空洞只读现场检查绑定（带 allowlist 的 ARCH 总绿不能替单条例外销账），`cleared` 一律逐笔 `blocked`。
- `waived`（REQ-185）：消费已核验的 `evidence.waived`（`seq` 唯一、不得复用），由 `closure_debt.waive_decision` 结合 `evidence_waiver.derive_debt_binding`、`closure.run_waiver_rerun` 与 `evidence_waiver.decide` 验真两步授权、独立性质评审原件与宿主当前树复跑；拒绝未绑定哈希、越不可豁免硬清单/四禁区或无独立性质评审的豁免。合法的 `review.waived` 只是占位，不能代替性质豁免。
- `adjudicated`（REQ-188）：消费已核验的 `finding.adjudicated@2`（`seq` 唯一、不得复用），经 `_live_artifact_hash` 读盘核对现行制品哈希并交 `gate_adjudication.decide_debt`（含 `_gate_binding` / `check_debt_binding`）核对同制品同版同哈希同门禁码与唯一操作员授权，原 finding 单列保留在报告的 `adjudication` 字段中。旧版评审裁决、`review_wrong` 或 `operator.override` 均拒；四笔急债亦禁止用普通裁决清偿。

## 覆盖与未完成

| 待办来源 | T03 的处理 |
|---|---|
| M10-BACKLOG G1/G2、讨论 §16 | 交付只读核对；督导仍须办理实际清偿及逐笔授权。操作员签发事件契约需另定，不能由 T03 私增。 |
| M2 输入清单 P-4（manual）、原收口门 | 核对 M1 原签收和到期字段；不改历史手工判据。 |
| M2 设计 §8、设计复核 §5、双机交接 | 入口引用、重派、评审通道与历史重收口不属 T03，维持原承接；占位切点与新裁决/豁免契约走各自已确认任务。 |

2026-12-01 施工预查不是正式收口：四笔独立授权和清偿凭证未随任务交付；当天另发现非历史项 DRW-0048 rev1、DRW-0049 rev20 缺处置。同一命令须在实际收口日重跑；不能用本说明或离线夹具充当凭证。
