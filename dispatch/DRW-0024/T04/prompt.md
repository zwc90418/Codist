<!-- preflight: task=DRW-0024/T04 drawing=DRW-0024 stage=build write=src/codist/review_report.py,tests/test_review_report.py,src/codist/review.py,src/codist/review_schema.py,src/codist/codes.py -->

# T04：review_report —— 落地 AC-20、AC-21、AC-23、AC-24、AC-25

你是施工 worker。按 `drawings/DRW-0024.md`（**rev1**）的 **T04** 施工。

## 派工前置（先自查）

- `DRW-0024` rev1 已激活，`current_task = DRW-0024/T04`（`py -m codist.next --json` 应给「派工 DRW-0024/T04」）。
- T01/T02/T03 已验收：`code_bundle`（束与重验）、`review_lenses`（三透镜 + delta）、`arch_rubric`（五条护城河）都在。
- **AC-23 的仓库夹具我已造好**：`reviews/RV-0007.json`（type=code 的 @2 报告）+ 它绑定的
  `dispatch/DRW-9997/T01/code-bundle.json`。`verify_bundle` 已验过。**不要改 `reviews/**` 与那个束**；
  你的 `check reviews/RV-0007 --blast` 必须直接过。

## 硬规矩

1. **只申请不自裁**：图里说不清就 `propose(repair|fix-only|continue)` + 理由并停手。
2. **禁止写**：`prd/**`、`arch/**`、`drawings/DRW-*.md`、`ledger/**`、`reviews/**`、`dispatch/**`、`arch/ratchet.json`。
3. **不许写 Git、不写账本、不跑 `--stage full`**。
4. **先红后绿**：C-01 必须真失败（测试存在、调真实接缝、因指定断言失败）。
5. **越界即报**：`created` `src/codist/review_report.py` + `tests/test_review_report.py`；
   `modified` `src/codist/review.py`、`src/codist/review_schema.py`、`src/codist/codes.py`。

## 额度（硬约束）

| 文件 | 现状 | 余量 | 怎么办 |
|---|---|---|---|
| `src/codist/review.py` | 2038 | +14 | 只加 CLI 接线 |
| `src/codist/review_schema.py` | 976 | **0** | **必须净 ≤ 0**：把报告校验/派生视图的实现搬进 `review_report.py`，这里只留 schema 常量与转发 |
| `src/codist/codes.py` | 215 | +185 | 码表可扩，每条带可执行 fix |
| `src/codist/review_report.py` | 新 | ≤400 | 报告校验、派生视图、blast、码表装配全放这里 |

**不许**删文档字符串/空行凑行数，**不许**改 `arch/ratchet.json`。随时用
`py -X utf8 dispatch/M8/tools/src_slack.py` 看余量；`py -X utf8 -m codist.arch check arch/ARCH-0001.md`
必须 exit 0 且不新增 `E_ARCH_RATCHET*`。

## 交付

1. **`review_report.py`（新，service）**：
   - 单文件 JSON 报告 = 唯一真值（AC-20）：`reviews/` 下**不得**出现 `review.jsonl`；校验器要能对"存在 jsonl"报错；
   - 人类可读视图**从报告派生**（AC-21）：删除后可重生成、逐字节一致；
   - **blast**（AC-23）：`undeclared = changed − declared`（从 code 束来，不重算 diff）；非空时必须有 break 栏 finding
     覆盖每条 undeclared 路径，否则 `E_REVIEW_BLAST_UNREPORTED`；
   - 码表（AC-24）：17 个 block 码保留 block 语义、每条带可执行 `fix`；**finding code 闭集只约束 `type=code`**，
     闭集外码即拒；非 code 报告沿用原规则；`PRD-0001.rev34.review.json` 里的 `P2-JOINT-AC` 按原字节回放仍保持原判；
   - 确定性（AC-25）：同一报告校验两次输出逐字节一致；失败**不写任何产物**。
2. **`review.py`（改，≤+14 行）**：`check` 子命令接受**位置参数报告路径**（如 `reviews/RV-0007`）、
   `--blast`、并从报告里**推断 `--type`**（不给 `--type` 时不再报 `E_FIELD_MISSING`）。
   这是 AC-23/AC-24 的命令硬合同：`{python} -m codist.review check reviews/RV-0007 --blast` 必须退出 0。
3. **`review_schema.py`（改，净 ≤ 0）**：只留 schema 常量与转发，实现搬进 `review_report.py`。
4. **`codes.py`（改）**：新增 `E_REVIEW_BLAST_UNREPORTED` 与需要的码，**每条带可执行 fix**。
5. **`tests/test_review_report.py`**：类 `ReviewReport`，七个方法名逐字：
   `test_single_json_source_of_truth`（C-01 红 / C-02 绿）、`test_derived_view_regenerates_identically`、
   `test_block_codes_code_only_allowlist_and_history_compat`、`test_deterministic_check_and_no_failed_artifacts`、
   `test_cli_blast_rejects_unreported`。

## 证据

```
py -X utf8 -m unittest tests.test_review_report.ReviewReport
py -X utf8 -m codist.review check reviews/RV-0007 --blast        # 必须 exit 0，且不给 --type
py -X utf8 -m unittest tests.test_review_schema tests.test_review_checks
py -X utf8 -m codist.arch check arch/ARCH-0001.md                # exit 0，无新增 E_ARCH_RATCHET*
py -X utf8 dispatch/M8/tools/src_slack.py                        # review_schema.py 余量 ≥ 0
```

## 自评审（P0/P1/P2 清零才写回执）

`py scripts/review.py --prompt-file <评审任务书> --out dispatch/DRW-0024/T04/review-rN.json --model gpt-6.2-astra --effort high --timeout 900 --retries 2`

## 回执 `dispatch/DRW-0024/T04/report.md`

结论 → 七步命令+退出码（C-01 贴红的那次）→ 搬迁清单与 `review_schema.py` 净行数 → AC-23 真实命令的输出 →
AC-24 的三条（闭集外码被拒 / 非 code 沿用 / rev34 回放原判逐字节）→ AC-25 两次校验的 sha256 →
自评审轮次与结论 → 未做/不确定项。末行 `STATUS: done` 或 `STATUS: propose`。

## 督导裁定一（先读 dispatch/DRW-0024/T04/ruling-1.md）——RV-0007 正例由你重建

1. **授权**写 `reviews/RV-0007.json` 与 `dispatch/DRW-9997/T01/**`（束 + 样例 + diff）；其余 `reviews/**` 仍禁写。
   我原来那份 `changed=[]`，正例是空的，我认这个错。
2. **正例四条同时满足**：① `changed` 非空、`declared` 空 → `undeclared` 非空；② `rubric.lenses.answer.findings` 里
   至少一条 `lens="break"` 且 `path` 指向该 undeclared；③ 报告与束按字节绑定；④ `check reviews/RV-0007 --blast`
   **不给 `--type`** 退出 0。
3. **负例**：同一个束去掉那条 break finding（或挪到 biz 栏）→ `check --blast` 必须 `E_REVIEW_BLAST_UNREPORTED` 退 2。
   不许用"删掉 undeclared"制造负例。
4. 我验收会独立复算 undeclared、核对 break 覆盖、跑正负两例、且不给 `--type`。
5. 其余不变：AC-20/21/24/25、CLI 位置参数 + `--blast` + 类型推断、额度（review.py ≤2102、review_schema.py ≤1016）、
   自评审 0 P1、`arch check` exit 0。

## 督导裁定二（先读 dispatch/DRW-0024/T04/ruling-2.md）——搬迁方向反了，`review_schema` 一行不改

1. **正确分工**：`review_schema.py`（**domain**）**净 0 一行不改**，继续做纯 `@2` 结构校验；
   `review_report.py`（**service**，≤400）import 它复用纯校验，自己负责报告绑定（束/作答/前报的 path+sha256）、
   派生视图、`--blast`（`changed − declared` + break 栏覆盖）；code finding 的**闭集码表放 `codes.py`**（+185），
   闭集**判定**放 `review_report`；`review.py`（cli）调 `review_report`。
   **domain 不得 import service**——我上一条写反了，作废。
2. **回归命令更正**（我笔误）：不要跑 `tests.test_review_schema`/`tests.test_review_checks`（不存在）。用
   `tests.test_review_report.ReviewReport` + `tests.test_m6_review.ReviewReport/ReviewInput/ReviewGates` +
   `tests.test_review_model tests.test_review_channel tests.test_review_record`。
3. C-01 的红（`E_FIELD_MISSING: --type`）正是要修的入口约束，修完必须绿。
4. 裁定十九仍有效（`reviews/RV-0007.json` + `dispatch/DRW-9997/**` 可写），正例四条硬判据不变。
5. 额度：`review.py` ≤2102、`codes.py` +185、`review_report.py` ≤400、`review_schema.py` **净 0**；
   自评审 0 P1；`arch check` exit 0。

## 督导裁定三（先读 dispatch/DRW-0024/T04/ruling-3.md）

1. **授权改 `src/codist/submit.py`**（基线 690 / 批准 800）与 `tests/test_submit*.py`：
   `accept_code` 必须与 `review check` 走**同一条链**（同一闭集码表、同一套作答/前报重验）；
   判据 = 同一束同一报告在两处入口给出同一结论，不许一处校验一处放行。回执给两处结论对照。
2. **旧 `RV-0007` 字节另存**（不许改历史）：清单里那条的 sha256 **不改不删**，把旧字节另存为
   `tests/fixtures/arch-history/RV-0007.json`，清单条目改指向该路径（字节不变）；`reviews/RV-0007.json`
   保留为新的非空正例，不回滚。回执写明"旧路径 → 新路径、sha256 未变"。
3. **`tests/test_review_lenses.py:108`** 允许修正：闭集外测试码要能证明"被拒"，不许用会被拒的输入断言通过；
   只改测试输入或新增断言，不放宽闭集判据。
4. **你自评审的 7 项 P1 按你的判据全修**，修完自评审必须 **0 P1**（P2 可留但逐条列）。
5. 额度：review.py ≤2102、review_report.py ≤400、codes.py +185、review_schema.py 净 0、submit.py ≤800；
   `arch check` exit 0 且无新增 `E_ARCH_RATCHET*`。

## 督导裁定四（先读 dispatch/DRW-0024/T04/ruling-4.md）

1. **静态例外只有一种**：冻结清单登记的 `path + sha256` 才算法历史，且只用于**回放/兼容**、不用于放行；
   可信身份来自清单（我签发），**不从报告自述的 `at`/`reviewer` 推断**。`reviews/RV-0007.json` 是当前正例，
   **必须走完整收据**（束/作答/派发绑定），不享受豁免。
2. **`check --view` 只输出字节到 stdout，不写盘**（只读角色写盘是越权）；要落盘用既有发布入口，不新开派生写入口。
3. **R2 四条全采纳**：① 报告绑定本次提交的 `dispatch_id`；② 第二轮起不许删前报冒充 baseline（缺前报即拒）；
   ③ 不许改 `run_report` 后缀跳过通道核验；④ 两个入口都拒绝 `reviews/` 子目录（对称）。
4. **旧消费者迁移授权**（只改断言与路径）：`tests/test_review_channel.py`、`tests/test_code_bundle.py`、
   `tests/test_review_lenses.py` 改成读单文件 JSON 报告；`tests/test_arch_rubric.py:208` 改指
   `tests/fixtures/arch-history/RV-0007.json`（字节/sha256 不变）。**不许**恢复 Markdown 双写、改冻结摘要、放宽判据。
5. 8 项 P1 按 R2 全修，自评审必须 **0 P1**；额度不变；`arch check` exit 0 且无新增 `E_ARCH_RATCHET*`。
6. 签收：七步 + AC-23 正负例 + 两入口对照 + 双跑逐字节一致 + `review_schema` 净 0 + 自评审 0 P1。

## 督导裁定五（先读 dispatch/DRW-0024/T04/ruling-5.md）

1. **旧报告按当轮快照核验，不判 stale**：每轮报告核对它自己那轮的
   `review-runs/<dispatch_id>/<round>/code-bundle.json`；**快照在就按快照核**，不因 live 束换版判早期报告 stale；
   **快照缺失** → `E_REVIEW_RECORD_STALE`（不回落 live 束、不拿新束顶替）。与 T02 的每轮隔离一致。
2. **冻结清单只用于回放**：正式放行链（`check` 接收、`accept_code` 放行）不得因"报告在清单里"跳过
   束/作答/派发绑定与 blast 覆盖中的任何一项。**授权**修 `src/codist/review_record_gate.py`（余量 164）
   与 `src/codist/arch_register.py`（余量 17，**别超**）。判据：**删掉清单文件后正式放行链结论不变**。
3. **两份缺现收据的旧夹具**按范围授权迁移（夹具建立处补齐路径/摘要/派发绑定），不许放宽判据/改 skip；回执列 `文件:行`。
4. R3 的 6 项 P1 全修，自评审必须 **0 P1**；额度不变；`arch check` exit 0 且无新增 `E_ARCH_RATCHET*`。

## 督导裁定六（先读 dispatch/DRW-0024/T04/ruling-6.md）

1. **轮次证据不许回退**：认定"第 N 轮已发布"的唯一证据是 `reviews/` 里的正式报告 + 其 `input.run{dispatch_id,round}`
   与本次派发一致 + 字节摘要匹配；报告绑定的**当轮束快照**必须存在且匹配，缺了即 `E_REVIEW_RECORD_STALE`。
   验收/放行**按当前最高轮**判：最高轮证据缺失 → **拒**，**不许**回退到较早轮仍通过。用例要造"第 N 轮候选被删、
   第 N-1 轮完好"的夹具，断言**拒**。
2. **授权改 `src/codist/review_checks.py:1458`** 及对应回归（余量 +14）：公开注册判据不得因报告在冻结清单里短路；
   判据 = 删掉清单文件后注册判据结论不变。余量不够就把纯判定搬进 `review_report.py`（263/400），`review_checks` 只留调用。
3. `true` 与 `1` 必须严格区分（`type(x) is int`，别用 `isinstance`）。
4. 签收：自评审 **0 P1**（P2 逐条列）+ 七步 + AC-23 正负例 + 160 项回归 + `review_schema` 净 0 + `arch check` exit 0。

## 督导裁定七（先读 dispatch/DRW-0024/T04/ruling-7.md）——`ReviewEntry` 两条旧断言迁移，不变量必须仍在

我独立复验发现 `tests/test_m6_review.ReviewEntry` 两条红（你未跑这个类）：
`test_c2:161` 断言产出 `*.report.md`（旧 Markdown 产物）；`test_c3:227` 目录替换用例的触发点（`os.link`）又失效。

1. 允许改 `tests/test_m6_review.py` 的 `ReviewEntry`，只做两件事：① 产物形状断言改成**单文件 JSON 报告**
   （按 AC-20，断言 `report=` 指向它；**不许**断言 Markdown 必须消失）；② 目录替换触发点移到你现在**实际**的发布动作上
   （硬链接/os.replace/写临时文件），断言不变：换掉 `reviews/` → `run` **退出非 0** + 被评制品字节不变 + 不写进换进来的目录。
2. **不变量必须仍在**：不许删这两条断言、不许只断言"退出码不为 0"而不管写没写盘。
3. 若触发点在当前实现里根本不存在，**照实写进回执并停手**，别构造必然失败的场景骗绿。
4. 自评审 0 P1；`arch check` exit 0；额度不变。
5. 回执必须贴：`ReviewEntry.test_c2`、`ReviewEntry.test_c3`、`tests.test_m6_review` 三条命令的输出。

## 督导裁定八（先读 dispatch/DRW-0024/T04/ruling-8.md）

1. **绑定不设第二权威**：`rubric.lenses{dispatch_id,round}` 就是绑定来源，**不要**再加 `input.run`。
   裁定六里那个名字只是我起的名，不是新字段要求。判据：删掉任一处，校验仍成立或显式失败。
2. **授权改 `src/codist/review_channel.py:1235`**（余量 +44）与发布中断回归：**正式 JSON 在同一发布锁内最后落位**，
   不变量 = "正式 JSON 可见 ⟺ 整批已提交"，保留 no-clobber 与整批回滚。
3. **三态都要用例**：① 停在提交点前 = 未发布（不许因此放行）；② 停在提交点后 = 已发布（候选缺失不退）；
   ③ 已发布后候选被删 = 按最高轮判 **拒**，不许降级到上一轮。
4. 不许靠调字典顺序绕过锁，必须走同一条加锁发布路径。
5. 修完自评审 **0 P1**（P2 逐条列）；七步 + AC-23 正负例 + 双跑一致 + `review_schema` 净 0 + `arch check` 0。

## 督导裁定九（先读 dispatch/DRW-0024/T04/ruling-9.md）

1. **支持面**：Windows NTFS、Linux ext4/xfs/btrfs/tmpfs、macOS APFS——判据是**启动时探测**
   （同目录临时文件 → `os.link` 到目标 → 读 `st_nlink` → 清理，三步任一不成立即不支持）；
   网络共享、FAT/exFAT、不保证硬链接语义的 overlay **明确不支持**。
2. **原语不可用 → 直接拒绝**：`E_CAPABILITY`（`/publish`），写清失败点与 fix；**禁止**降级 copy+rename、
   禁止"尽力而为"、禁止重试到超时。
3. **已可见 = 已提交，不许回滚**：回滚只允许发生在正式 JSON 可见**之前**；可见之后不许删/替换那份报告，
   只能返回非 0 并显式标记不一致，或成功返回。
4. **`run` 返回 0 前必须自检**：读回已发布报告核字节、断言无残留临时文件/硬链接、断言 `reviews/` 无半成品；
   任一不成立即返回非 0。
5. 补发布边界回归（提交点前/后、残留、原语不可用各一条），自评审 **0 P1**；其余签收条件不变。

## 督导裁定十（第 11 轮）

1. **两个新红是 P1，不是 P2。** 我在 HEAD 工作树逐个实跑过：
   - `tests.test_worker_contract.ReviewEntry.test_c5`：HEAD `OK`，现在 `FAIL`（`len(reports)==0`）。
   - `tests.test_agents_config.test_configured_review_limit_blocks_next_run_before_channel`：
     HEAD 6 例全 `OK`，现在 `review.run` 返回 2（还在产 Markdown `delta.report.md`）。
   判据固定：**HEAD 绿、现在红的测试一律 P1**。"旧测试""不在原写集""消费者未迁移"都不是理由。
2. 写集补充授权：`tests/test_agents_config.py`（只此一个文件，其他写集不变）。
3. 两条都必须**迁移**，不许删、不许 skip、不许放宽断言：
   - `test_c5`：从 `run` 回执里读正式报告路径 → 直接解析那份 JSON → 保留 `@2`/`type`/`artifact.kind`
     断言；"缺 mode/stage/coverage/pins 被拒"的负例一字不改。
   - `test_configured_review_limit_blocks_next_run_before_channel`：finding 码换闭集内的；
     第一轮产出的正式 JSON 用来绑定第二轮（不要自造 Markdown）；第三轮断言拒码 + 通道未被调用 +
     产物字节不变。
4. **报告交接方式（流程，不是代码）**：`run_worker` 用 `codex -o` 把**你最后一条聊天消息**写进
   `report.md`。所以最后一条消息必须是**完整回执本体**（七步证据表、AC-23/24/25、回归计数、
   P0/P1/P2 列举），结尾 `STATUS: done`；在会话里另外写 `report.md` 会被你自己的最后一条消息覆盖。
5. **自检硬门**：写 `STATUS: done` 之前必须实跑并贴出 exit：
   `tests.test_worker_contract`、`tests.test_agents_config`、`tests.test_m6_review`、
   `tests.test_review_report`、`tests.test_submit_review_report`、`tests.test_code_bundle`、
   `tests.test_review_channel`、`tests.test_review_lenses`、`tests.test_arch_rubric`——**全 `OK`**。
   任一条红，不许写 `STATUS: done`；写 `STATUS: propose` 并说明差什么。
6. 四项 P2 仍是债，不在本轮；但 P2 #3/#4 说的"旧测试仍失败"必须在本轮**消失**。
   其余签收条件（`review_schema.py` 逐字节不变、`arch check` 退出 0、不写 Git/账本）不变。
