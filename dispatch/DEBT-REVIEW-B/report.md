STATUS: done

# DEBT-REVIEW-B：M4–M6 六张历史图纸补审回执

## 结论（先行）

6 张图各跑了**一次真实 codex `gpt-6-astra` / `reasoning_effort=high` 只读评审**（`-s read-only`，未跑任何测试套件），6 次 `codex exec` **全部 exit 0**，原始报告全部落盘。合计发现 **P0 0 / P1 13 / P2 11 / P3 0**：5 张判 `fail`，`DRW-0018` 判 `pass-with-notes`。6 份 `codist/review@2` 记录已落盘并通过 schema 校验；6 份记录经 `review_checks.gates` 跑出的 `registration` **实际值全部是 `fail`**，原因见 §5，**没有**为好看改写任何结论。图纸一个字未改，未注册，未 Git。

| 图纸 | rev | codex exit | 耗时 | P0/P1/P2/P3 | 报告结论 | `registration` 实际值 |
|---|---|---|---|---|---|---|
| DRW-0013 | 1 | 0 | 361.5s | 0/3/1/0 | fail | fail |
| DRW-0014 | 1 | 0 | 261.5s | 0/2/2/0 | fail | fail |
| DRW-0015 | 2 | 0 | 326.7s | 0/2/1/0 | fail | fail |
| DRW-0016 | 4 | 0 | 304.7s | 0/3/2/0 | fail | fail |
| DRW-0018 | 3 | 0 | 191.2s | 0/0/3/0 | pass-with-notes | fail |
| DRW-0019 | 4 | 0 | 411.2s | 0/3/2/0 | fail | fail |

## 1. codex 调用（逐张真跑，输出落盘）

每张图的调用（`-C F:\codist`、`-o` 指向该图报告）：

```
Get-Content dispatch/DEBT-REVIEW-B/prompts/<ID>.r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DEBT-REVIEW-B/reviews/<ID>.rev<N>.r1.md -
```

| 图纸 | 评审题目 | 原始报告 | 退出码 / 起止（+08:00） |
|---|---|---|---|
| DRW-0013 | `dispatch/DEBT-REVIEW-B/prompts/DRW-0013.r1.md` | `dispatch/DEBT-REVIEW-B/reviews/DRW-0013.rev1.r1.md` | 0 / 01:23:58→01:29:59 |
| DRW-0014 | `dispatch/DEBT-REVIEW-B/prompts/DRW-0014.r1.md` | `dispatch/DEBT-REVIEW-B/reviews/DRW-0014.rev1.r1.md` | 0 / 01:20:46→01:25:08 |
| DRW-0015 | `dispatch/DEBT-REVIEW-B/prompts/DRW-0015.r1.md` | `dispatch/DEBT-REVIEW-B/reviews/DRW-0015.rev2.r1.md` | 0 / 01:25:08→01:30:34 |
| DRW-0016 | `dispatch/DEBT-REVIEW-B/prompts/DRW-0016.r1.md` | `dispatch/DEBT-REVIEW-B/reviews/DRW-0016.rev4.r1.md` | 0 / 01:20:48→01:25:53 |
| DRW-0018 | `dispatch/DEBT-REVIEW-B/prompts/DRW-0018.r1.md` | `dispatch/DEBT-REVIEW-B/reviews/DRW-0018.rev3.r1.md` | 0 / 01:20:46→01:23:57 |
| DRW-0019 | `dispatch/DEBT-REVIEW-B/prompts/DRW-0019.r1.md` | `dispatch/DEBT-REVIEW-B/reviews/DRW-0019.rev4.r1.md` | 0 / 01:25:53→01:32:44 |

退出码、起止与完整命令另存 `dispatch/DEBT-REVIEW-B/run/<ID>.rev<N>.r1.exit.json`，codex 原始 stdout/stderr 存同目录 `<ID>.rev<N>.r1.log`（未删）。六份题目都点名了同一套五问（机器块/正文一致、判据可执行、追溯成立、ARCH 模块与层一致、与 PRD rev32 / ARCH rev17 的冲突）、同一套 P0–P3 定级与同一段末尾计数格式；DRW-0016/0019 另加了 REQ-142/143 的评审与收口链路比对要求。

## 2. 六份评审记录（`codist/review@2`）

`input.artifact.sha256` / `bytes_len` 一律取该图**当前字节**；`input.pins` = PRD rev32（`ce1a577a…`，账本 prd_hash）+ ARCH rev17（`aa524085…`）；`at` 为落盘真实时间 `+08:00`；`reviewer` = `{by:"codex-gpt-6-astra", role:"独立评审", independence_declared:true}`；`brief` 329–341 字（≤600）。`mode`/`stage` 由 `review_model.axes` 打印的实际值填写（见 §6.2）。

| 记录 | 字节 | 记录文件 sha256 | `artifact.sha256` == `drawings/<ID>.md` 字节 sha256 | 计数/结论与报告逐字一致 |
|---|---|---|---|---|
| `reviews/DRW-0013.rev1.review.json` | 6814 | `1b10ad122f29520d9b3db591a85d7637c615bfc28846906c087d3529905eb1a0` | 是（`10595220…`） | 是 |
| `reviews/DRW-0014.rev1.review.json` | 6999 | `d37876b2a3a5e5df50534def3b7a200c864a688ab356f521bfd4456a8b92fe9e` | 是（`08bf7224…`） | 是 |
| `reviews/DRW-0015.rev2.review.json` | 5813 | `3ae79c7e4f21860ad31b629f5b8f6fe57ff686db7104588004b8ee5068391854` | 是（`e3e81f18…`） | 是 |
| `reviews/DRW-0016.rev4.review.json` | 8811 | `49e09643c2d963017d19307433639834d31a8c121c61ae117d0e2babaddafa85` | 是（`ccede0be…`） | 是 |
| `reviews/DRW-0018.rev3.review.json` | 5308 | `a419457f554a5639ea571b1a65e70e9b77faa362dca8efb4032328fcda955380` | 是（`179073ed…`） | 是 |
| `reviews/DRW-0019.rev4.review.json` | 8071 | `8a1f82f1c9837f0ff13f98cf483015b6bf53e699406edaab773b94aabd50891c` | 是（`8e0acff6…`） | 是 |

自检脚本：`dispatch/DEBT-REVIEW-B/run/verify.py`（重读每份记录 → `review_schema.validate_report` → 重算图纸字节 sha256 与材料 sha256 → 用 `review_checks.gates` 跑注册门 → 逐字比对报告里的 `p0…p3`/`conclusion`），结果存 `dispatch/DEBT-REVIEW-B/run/verify.json`。六份记录 `schema_problems=[]`、`materials` 全部命中盘上字节、`counts_agree=true`、`conclusion_agrees=true`。材料清单：图纸本身、`arch/ARCH-0001.rev17.md`、`prd/PRD-0001.md`、`prd/PRD-0001.rev32.json`、该图的评审题目（`arch/ARCH-0001.md` 为何改用 rev17 快照，见 §6.1）。

## 3. findings 汇总（`dispatch/DEBT-REVIEW-B/findings.json`）

`codist/debt-sweep@1`，`group:"B"`，6 个 item、**共 24 条**（P1 13 + P2 11，P0/P3 各 0），文件 sha256 `408e887943cac4aca02b7f0de0582d4b5096804e0c9a59516d41a6a7a0d8db7b`。每条都带 `severity/summary/path/owner:"supervisor"/due:"2026-12-31"`；未降级、未删条目。

## 4. P0 / P1 明细（P0 为 0，逐条 P1）

**P0：无。** 13 条 P1 全部带 `owner:"supervisor"`、`due:"2026-12-31"`：

| # | 图纸 | 位置 | 摘要 |
|---|---|---|---|
| 1 | DRW-0013 rev1 | `drawings/DRW-0013.md:1132` | T04 的交付超出其模块写权 |
| 2 | DRW-0013 rev1 | `drawings/DRW-0013.md:503` | 将应报告的能力缺口当成坏输入，阻断评估报告 |
| 3 | DRW-0013 rev1 | `drawings/DRW-0013.md:1675` | T07 指定收据没有提供合同要求的独立 PRD 评审 |
| 4 | DRW-0014 rev1 | `drawings/DRW-0014.md:1401` | 回滚缺影响面记录的拒绝判据没有兑现 |
| 5 | DRW-0014 rev1 | `drawings/DRW-0014.md:2648` | 四类制品矩阵实际只覆盖两类制品的阻塞判定 |
| 6 | DRW-0015 rev2 | `drawings/DRW-0015.md:756` | T01 遗漏路由不一致的拒收要求 |
| 7 | DRW-0015 rev2 | `drawings/DRW-0015.md:1877` | 将「影响记录必须声明无映射」缩成候选命令打印文案 |
| 8 | DRW-0016 rev4 | `drawings/DRW-0016.md:2554` | T07 明确排除当前合同要求的 code 类型 |
| 9 | DRW-0016 rev4 | `drawings/DRW-0016.md:2929` | 全文件字节绑定会使合法签署作废评审 |
| 10 | DRW-0016 rev4 | `drawings/DRW-0016.md:2509` | 红灯证据没有转绿出口，迫使探针永久失败 |
| 11 | DRW-0019 rev4 | `drawings/DRW-0019.md:1792` | skill 交付缺少现行提交与权限合同的验收 |
| 12 | DRW-0019 rev4 | `drawings/DRW-0019.md:247` | 以旧 type 闭集排除 code，削弱复用验收 |
| 13 | DRW-0019 rev4 | `drawings/DRW-0019.md:1362` | 评审预算只有声明，没有执行与拒绝证据 |

P2 11 条（含 1 条指到测试文件）也已全部进 `findings.json`：`DRW-0013:406`、`DRW-0014:927`、`DRW-0014:2774`、`tests/test_impact_prd_no_mapping.py:81`（DRW-0015）、`DRW-0016:734`、`DRW-0016:2807`、`DRW-0018:337`、`DRW-0018:146`、`DRW-0018:582`、`DRW-0019:1239`、`DRW-0019:1162`。

## 5. `registration` 的实际值（全部 fail，未改写）

`review_checks.gates(..., report=<记录>, artifact={<独立 scope>}, owner="supervisor", due="2026-12-31")` 的实测值：

| 图纸 | registration | 门给出的理由（原文要点） |
|---|---|---|
| DRW-0013 | fail | 图纸声明的 PRD rev17 / ARCH rev3 pin 不在 pins；`conclusion=fail` 不能注册；P1 F1/F2/F3 未清 |
| DRW-0014 | fail | 声明的 PRD rev19 / ARCH rev4 pin 不在 pins；`conclusion=fail`；P1 F1/F2 未清 |
| DRW-0015 | fail | 声明的 PRD rev22 / ARCH rev8 pin 不在 pins；`conclusion=fail`；P1 F1/F2 未清 |
| DRW-0016 | fail | 声明的 PRD rev31 pin 不在 pins（ARCH rev17 恰好一致）；`conclusion=fail`；P1 F1/F2/F3 未清 |
| DRW-0018 | fail | **仅**因声明的 PRD rev30 / ARCH rev16 pin 不在 pins（结论 `pass-with-notes` 本身可注册） |
| DRW-0019 | fail | 声明的 PRD rev31 pin 不在 pins；`conclusion=fail`；P1 F1/F2/F3 未清 |

这道门目前对**历史图纸**存在结构性两难，记录在此供督导裁量（不改门、不改图纸）：报告的 `pins` 按本轮派工要求钉当前上游（PRD rev32 / ARCH rev17）→ `_check_pins` 通过，但图纸自己声明的历史 pin 会被 `_required_pin_missing` 判「缺失或被改」；反过来把历史 pin 写进 `pins` → 会被 `_check_pins` 判「上游已升版、结论作废」。两边都过不了，所以这 6 份记录**本轮不可能成为注册依据**，只能作为补审证据与债务登记——这正是 §4 那 13 条 P1 与 §3 的债要交给下一轮的原因。

## 6. 偏差与环境事实（如实记录）

### 6.1 ARCH rev18 未注册，工作稿评审期间被并发会话改写

- 写题目时（01:17–01:19）`arch/ARCH-0001.md` 的机器块是 `revision: 17`（sha256 `eac6f6e4…`，与账本 rev17 快照同值），题目因此写「ARCH 当前 rev17（rev18 尚未注册）」。
- 评审期间 **01:25:21** 该文件被并发会话（`dispatch/ARCH-REV18/` 正在跑 codex r1/r2）改写成 **rev18 候选**（`revision: 18`，sha256 `246fc920…`）。截至本回执，账本 `HEAD` 仍是 `last_seq=242`、最后一条 `arch.registered` 是 rev17（seq 234），`arch/ARCH-0001.rev18.md` 快照不存在 → **rev18 未注册**。
- 因此 `input.pins.arch` 按**已注册**的 rev17（`aa524085…`）填，`brief` 里写明这一事实；`materials` 绑**不可变**的 `arch/ARCH-0001.rev17.md`（`eac6f6e4…`），而不是正在被改写的 `arch/ARCH-0001.md`——否则材料哈希落盘即陈旧。若督导要求材料必须列工作稿，请在 ARCH rev18 注册后重跑本组一次。
- 若按字面「文件里 revision 一旦是 18 就用 18」去钉 rev18，`_check_pins` 会因为没有已注册 rev18 而直接判 pin 不成立，记录会自相矛盾；故按派工的实质条件（**已注册**才可作 pin）处理。

### 6.2 `mode` / `stage` 的取法

`review_model.axes('.', 'drawing', 'drawings/<ID>.md')` 对**工作稿**返回的是「下一个目标 revision」（DRW-0013 报 revision 2、DRW-0016 报 revision 5……），与本轮实际评审的已注册 rev 不是一回事。因此记录里的 `mode`/`stage` 取同一函数对**该 rev 的注册快照** `drawings/<ID>.rev<N>.json` 的打印值（不猜）：

| 图纸 | 记录用（注册快照） | 工作稿路径的打印值（未采用，仅供参考） |
|---|---|---|
| DRW-0013 | mode=baseline, stage=已出图未开工 | delta / 已出图未开工 / revision 2 |
| DRW-0014 | mode=baseline, stage=已完工 | delta / 已完工 / revision 2 |
| DRW-0015 | mode=delta, stage=已完工 | delta / 已完工 / revision 3 |
| DRW-0016 | mode=delta, stage=已完工 | delta / 已完工 / revision 5 |
| DRW-0018 | mode=delta, stage=已完工 | delta / 已完工 / revision 4 |
| DRW-0019 | mode=delta, stage=已完工 | delta / 已完工 / revision 5 |

`DRW-0013` 的 `stage=已出图未开工` 是 `review_model` 的真实输出：该图 `drawing.validated` 事件（seq 163）payload 里没有 `milestone` 字段，strict scope 下 M3 的 `milestone.closed` 归属不到本图，所以不算完工。这是机器值，未改，也未据此改图。

### 6.3 两个 PRD 哈希不是一回事

`pins.prd.hash` 用账本 `prd.registered` 的 **prd_hash** `ce1a577a…`（下游 pin 认这个内容哈希）；`materials["prd/PRD-0001.md"]` 用该文件**当前字节**的 sha256 `5384d56b…`。两者不同属正常（内容哈希 ≠ 快照字节哈希），`input.artifact.sha256` 一律用**图纸文件当前字节**的 sha256。

## 7. 同名占位退役（删了 5 个，其余 45 个未动）

按「占位与本次评审 rev 相同即退役」的规则，评审记录落盘后删除（删除前逐个断言 `schema=codist/placeholder@1`、`artifact.id` 与 `artifact.rev` 与本次一致，并记下删除前 sha256）：

| 删除的占位 | rev | 删除前 sha256 |
|---|---|---|
| `reviews/DRW-0014.rev1.placeholder.json` | 1 | `4cc8afac235be7e3261ea6f1a08fee1ce44bb136252c99e32d20aeb3fe456a1a` |
| `reviews/DRW-0015.rev2.placeholder.json` | 2 | `62a650a016b82247cf3b80206213a986151b1f456bc43b74a205e64cc61009dc` |
| `reviews/DRW-0016.rev4.placeholder.json` | 4 | `55800dc69cbe92c627b15de1984c84c3c7b50918614b4c2f7729e86715b712be` |
| `reviews/DRW-0018.rev3.placeholder.json` | 3 | `062f7d5e8db05eaceac8b831694cca2d3b801c3b4266a4f5172a50f6eb984d6f` |
| `reviews/DRW-0019.rev4.placeholder.json` | 4 | `cdec5c0294d019fee65d818b498f3a931e1a345ee79b1db44e865f38e75a4421` |

**一处与派工清单的差异，需明示**：派工第 6 条只列了 4 个同名占位（0014 rev1 / 0015 rev2 / 0018 rev3 / 0019 rev4），但 `reviews/DRW-0016.rev4.placeholder.json` **实际存在且 rev=4 与本次评审相同**，按同一条规则的实质（占位是「未评审」的债据，真实评审已到即退役）一并删除并在此登记。不同 rev 的占位一律未动，例如 `DRW-0015.rev1`、`DRW-0016.rev1/rev2/rev3`、`DRW-0018.rev1/rev2`、`DRW-0019.rev1/rev2/rev3`、`DRW-0017.rev1`、全部 `ARCH-*`/`MILESTONES.*`/`PRD-0001.rev19…27` 占位。删除清单存 `dispatch/DEBT-REVIEW-B/run/placeholders.json`，git 历史留痕。

## 8. 明确没碰的东西

- **没改图纸**：`drawings/` 下任何文件都未写（`git status --short drawings/` 为空）；`artifact.sha256` 与盘上字节逐张复核一致。
- **没碰**：`prd/`、`arch/`、`ledger/`、`src/`、`tests/`、`reviews/P2-DEBT.json`、`reviews/REVIEW-DEBT.json`。
- **没注册、没 Git**：未跑 `drawing register` / `arch register` / `prd register`，未 commit / add / reset。
- 并发会话留下的、**不是本 worker 写的**改动（供督导区分）：`arch/ARCH-0001.md` 的 `M`（01:25:21 起，ARCH-REV18 会话）、`reviews/P2-DEBT.json` 的 `M`（mtime 01:18:54）、`reviews/DRW-0004.rev5.review.json`（另组 DEBT-REVIEW-A 产物）。本 worker 只新增 `reviews/DRW-0013/0014/0015/0016/0018/0019` 六份 `.review.json` 并按 §7 删了五个占位。
- 本轮所有产物都在 `dispatch/DEBT-REVIEW-B/**` 与上述 6 份 `reviews/*.review.json` 之内。

## 9. 证据文件

- 题目：`dispatch/DEBT-REVIEW-B/prompts/<ID>.r1.md`（6 份）
- 原始报告：`dispatch/DEBT-REVIEW-B/reviews/<ID>.rev<N>.r1.md`（6 份）
- 评审记录：`reviews/<ID>.rev<N>.review.json`（6 份，见 §2 哈希）
- 汇总：`dispatch/DEBT-REVIEW-B/findings.json`（24 条）
- 过程证据：`dispatch/DEBT-REVIEW-B/run/` 下 `<ID>.rev<N>.r1.exit.json`、`.r1.log`、`verify.json`、`records_summary.json`、`placeholders.json`、`dump.json`
- 只读脚本：`dispatch/DEBT-REVIEW-B/run/dump_drawings.py`、`make_prompts.py`、`run_review.ps1`、`make_records.py`、`verify.py`、`make_findings.py`、`retire_placeholders.py`
