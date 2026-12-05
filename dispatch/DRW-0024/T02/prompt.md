# T02：review_lenses —— 三透镜与增量判据（REQ-12 / AC-18 c1–c5、REQ-13 / AC-19）

你是施工 worker。按 `drawings/DRW-0024.md`（**rev1**，`drawing_hash=5063bb63…`）的 **T02** 施工，交付
`AC-18/c1–c5` 与 `AC-19`。

## 派工前置（先自查）

- `DRW-0024` rev1 已激活，`current_task = DRW-0024/T02`（`py -m codist.next --json` 应给「派工 DRW-0024/T02」）。
- T01 已验收：`src/codist/code_bundle.py` 已存在（清单=唯一受审对象），`review run` 与 `accept_code` 已共用
  `code_bundle.verify_bundle`。

## 硬规矩

1. **只申请不自裁**：图里说不清就 `propose(repair|fix-only|continue)` + 理由并停手。
2. **禁止写**：`prd/**`、`arch/ARCH-0001*.md`、`drawings/DRW-*.md`、`ledger/**`、`reviews/**`、`docs/prd-contract-baseline.json`、`review_debt.py`、`arch_ratchet.py`、`closure_model.py`、`portability.py`。
3. **不许写 Git**；不跑 `--stage full`；不写账本。
4. **先红后绿**：C-01 必须真失败（测试存在、调用真实接缝、因指定断言失败）。
5. **越界即报**：授权集 = `src/codist/review_lenses.py`（新）、`tests/test_review_lenses.py`（新）、`src/codist/review.py`、`src/codist/review_model.py`。别的文件先 `propose`。

## 交付

1. `src/codist/review_lenses.py`（新，**domain**，纯判定）：
   - **baseline 三透镜**：`biz`（REQ/AC 覆盖、真实断言、恒真断言/未调用受审逻辑/漏条件）、`break`（全 diff、邻近调用方、
     非空 `undeclared`、并发/异常/资源边界——不适用须显式说明）、`arch`（只引已确认清单的 rule；未确认 → `BLOCK_CONFIRM_REQUIRED`；缺证据的升级不接收）；
   - **预筛门**：本地硬门禁（`code_facts`）红 → 直接报错退出，**通道调用次数为 0**；
   - **delta**：只核旧未结 finding + 增量 diff + 最新 `code_facts`；旧未改行新增非 P0 阻塞即拒；`prior_report` 与 `delta_diff`
     的 sha256 绑定；**旧报告的未结 finding 不得被新 delta 忽略**；
   - **越界**：`changed − declared` 只由 `code_bundle` 算一次；本模块只判"break 栏 finding 是否覆盖每个 undeclared 路径"。
2. `src/codist/review.py` + `src/codist/review_model.py`（改）：把三透镜与 delta 真接进 `review run`——
   真实链路必须是「预筛 → **一次假通道评审调用** → 结构化作答 → 组装 → `check` 接收」的最小闭环
   （运行记录不算放行报告，测试不得手拼报告冒充生产者输出）；`review_model.axes` 对 code 给出真实 delta 轴。
3. `tests/test_review_lenses.py`：类 `ReviewLenses`，方法名逐字：
   `test_baseline_single_call_three_lenses_boundaries_no_tests_and_fake_assertions`、
   `test_baseline_rejects_each_missing_lens`、`test_prescreen_failure_exits_without_channel_call`、
   `test_delta_rejects_new_p1_on_unchanged_lines`、`test_nonempty_undeclared_requires_finding`、
   `test_arch_requires_confirmed_rules`。

## 干跑处置里属于你的硬点（必须照做）

- **层边界**：`review_lenses` 是 domain，**不许 import** `code_bundle`/任何 service；清单由 CLI 读取后以纯数据
  （`code_facts`、`changed`、`declared`）注入。`review_lenses#ReviewLenses` 的 `consumes` 只写真实消费者。
- **AC-18 反例要能红**：恒真断言、未调用受审逻辑、漏条件、只引测试行号就判已覆盖、`break` 不适用却未解释、
  `undeclared` 只在别栏且 break 未引用 —— 这几类都要有成对输入（好的通过、坏的被拒）。
- **delta 范围**：只验"新 P1 落在未改行被拒"不算完；还要验旧未结 finding 仍被核、最新 `code_facts` 生效、
  P0 例外不被误拒。
- **arch 栏**：`rule` 必须存在于**已确认清单**；未确认清单 → 硬阻塞 `BLOCK_CONFIRM_REQUIRED`，且不产出 arch 栏 finding。

## 证据

```
py -m unittest tests.test_review_lenses.ReviewLenses
py -m unittest tests.test_review_model tests.test_review_checks tests.test_review_channel
py -m codist.arch check arch/ARCH-0001.md     # 0 error；planned 告警 +1（review_lenses）
```

## 自评审（P0/P1/P2 清零才写回执）

`py scripts/review.py --prompt-file <review 任务书> --out dispatch/DRW-0024/T02/review-rN.json --model gpt-6.2-astra --effort high --timeout 900 --retries 2`

## 回执 `dispatch/DRW-0024/T02/report.md`

结论；改了哪些文件；6 条 case 的命令+退出码+关键输出；"真实链路"证据（假通道调用次数、结构化作答落进报告的字段）；
三透镜反例各一条；delta 的 sha256 绑定证据；层边界证据（`review_lenses` 无 service import）；自评审轮次与结论；
未做/不确定项。末行 `STATUS: done` 或 `STATUS: propose`。

## 督导裁定一（先读 dispatch/DRW-0024/T02/ruling-1.md）

1. 图 rev1 的 T02/D-01.consumes: code_bundle#CodeBundle 是**图纸缺陷**，以裁定一为准：
eview_lenses 是 domain，
   **不许 import 任何 service**；清单由 
eview run 读取并核字节，把 code_facts/changed/declared/diff 作为**纯数据**注入。
2. 该 consumes 边**跳过不实现**，在回执里写明"按裁定一未实现该边"。
3. 机器块的两处缺陷合并挂账 M8B-DRW0024-REV2（due=M8b 收口前），下一次升版一次性修；补之前以裁定一为准。
4. 其余验收不变（6 条 case、真链路、预筛零调用、delta 绑定、arch 已确认清单）。
## 督导裁定二（先读 dispatch/DRW-0024/T02/ruling-2.md）

1. 「已确认的架构纪律清单」= codist.doctor 规则块的权威（
ules_check/inject_rules，R1–R22 + M1），**不新造文件**；
   
eview_lenses 不 import doctor，由 CLI/service 把 {state, rules[]} 作为**纯数据**注入；状态非 OK →
   BLOCK_CONFIRM_REQUIRED 且不产出 arch finding；finding 的 
ule 必须在注入的 
ules[] 里。
2. **授权**迁移 	ests/test_review_channel.py 夹具：临时根里先注入已确认规则块让原路径仍退出 0；另加未确认情形断言
   BLOCK_CONFIRM_REQUIRED 且通道 0 次。只准改夹具与新增断言，不许删用例/放宽断言。
3. **回归命令更正**（我上一条写错了）：不跑 	ests.test_review_checks（不存在）；
   改为 py -m unittest tests.test_review_model tests.test_review_channel（当前 44 例绿）。
## 督导裁定三（先读 dispatch/DRW-0024/T02/ruling-3.md）

1. 新增合同 codist/discipline@1（rch/discipline.json）：{schema, confirmed, confirmed_by, confirmed_at, capability_ref, rules[], note}。
   **我已落**：本仓 rch/discipline.json（R1–R22 + M1，confirmed:true）。你只读，不要改。
2. 交付：
eview_lenses.discipline_state(payload) 纯函数（missing/不可解析/confirmed!=true/空 
ules → unconfirmed
   → BLOCK_CONFIRM_REQUIRED 且不产 arch finding；confirmed → finding 的 
ule 必须 ∈ 
ules，否则拒收）；
   
eview run 在 arch 透镜前读该文件并注入（domain 不读盘）。
3. AC-19 的 case 用未确认夹具（missing / confirmed:false / 空 
ules）断言阻塞；另加"rule ∉ 清单即拒"一条。
4. 	ests/test_review_channel.py 夹具写一份已确认 rch/discipline.json，原路径仍退出 0。
## 督导裁定四（先读 dispatch/DRW-0024/T02/ruling-4.md）

1. **一次性授权**：凡测试夹具在临时根里调用 
eview run --type code 的，都可以在该临时根**新增**一份已确认
   rch/discipline.json（R1–R22 + M1，confirmed:true，confirmed_by:"supervisor"，capability_ref 用测试内固定串）。
   点名的：	ests/test_code_bundle.py、	ests/test_worker_contract.py、	ests/test_review_channel.py；
   其它被同一原因打红的，同样只能在**夹具建立处加文件**；不许删用例、不许放宽断言、不许改被测语义。
2. 回执里逐个列出你加过确认件的测试文件与行号。
3. **接缝归属**：结构化评审调用的边界在 CLI 层（
eview run：读清单 → 读 rch/discipline.json → 注入数据 →
   一次通道调用 → 交给 
eview_lenses 判 → 组装报告 → check 接收）。测试可替换"通道调用"这一个边界，
   **不许替换报告组装与校验**。

## 督导裁定五（先读 dispatch/DRW-0024/T02/ruling-5.md）

1. **三栏作答的生产来源定死**：预筛通过后**恰好一次**评审通道调用，题面要求 JSON-only 三栏作答
   （{lenses:{biz,break,arch}, findings:[...]}）；解析在 CLI/service 层（提取第一个完整 JSON 对象，
   禁止猜字段/补全）；解析失败 = 空作答 = 按缺栏拒收（**不新增错误码**）。
2. **次数**：预筛红 0 次；正常路径透镜 1 次；
euse/probe 是既有独立动作，不计入。
3. **既有夹具授权**（裁定四的补充）：	ests/test_review_channel.py 的假通道与 	ests/fixtures/**、
   以及 	ests/test_code_bundle.py/	ests/test_worker_contract.py/	ests/test_review_model.py 里
   code 成功路径的夹具，都**可以**在通道应答层补完整三栏作答；固化了旧合同的断言（报告不得含 rubric）
   改成新合同。不许替换 
eview_lenses.evaluate/报告组装/check，不许删用例或 skip。
4. 其余交付不变（6 条 case、6 个方法名）；回执加一节「通道协议证据」：题面前 N 行、三个计数、坏应答三条被拒。

## 督导裁定六（先读 dispatch/DRW-0024/T02/ruling-6.md）

1. **通道正文字面合同**：
eview run --type code 调 channel_adapter.Adapter.execute(group, ExecRequest(...))
   **恰好一次**（
eview 是 cli、channel_adapter 是 io，cli→io 合法）；正文读 ExecResult.stdout 指向的文件
   （次选 output_file），从正文提取第一个完整 JSON 对象；坏正文 = 空作答 = 缺栏拒收。
   假通道就是实现 execute 的假 Adapter，断言调用次数。
2. **写集新增**（棘轮额度已给）：src/codist/channel_adapter.py（只加只读辅助）、
   src/codist/review_channel.py（只加配置→Adapter 的薄函数，若需要）、	ests/review_fakes.py（新，假 Adapter 与正文夹具）。
3. **预筛红判据**：code_facts.arch_check.exit != 0 或 code_facts.tests.exit != 0，只这两条；
   undeclared 非空不是预筛红。红 → 退出非 0、execute 0 次、不写 
eview.requested。
   若 code_facts 没有可读 exit 字段，回执点名缺的键与生成处，**不要**自造收据、不要改 code_bundle。
4. **delta 绑定归属**：prior_report_sha256/delta_diff_sha256 进**报告**不进**束**；束哈希口径不变；
   只在同任务第二轮校验。不该出现 stale；若复现，给最小复现，我来定归属，不许放宽判据。
5. c1 追加断言 execute == 1、c3 追加断言 execute == 0；其余交付不变。

## 督导裁定七（先读 dispatch/DRW-0024/T02/ruling-7.md）

1. **裁定六第 3 条作废**：ARCH rev30 顺延到 M8 收口批（我撤销了授权，seq 389），今夜**没有**新增额度。
   channel_adapter.py 余量 0，**不许改**。
2. **按余量放**：
eview.py 只加编排 **≤14 行**；
eview_channel.py **≤+18 行**（一次 execute + 读 stdout 文件为正文）；
   
eview_lenses.py（新）放题面构造/解析/三透镜判定，**≤400 行**（图纸 ceilings.file_lines=400）。
3. 纯逻辑一律进 
eview_lenses，别摊到其余模块；rch_impact/
ext 有余量但不是它的家。
4. 放不下就 propose，回执给：差哪个文件几行、为什么不能挪、最小额度与理由。**不许**改 rch/ratchet.json、
   不许删文档字符串或空行凑数。
5. 自评审前先跑 py -X utf8 -m codist.arch check arch/ARCH-0001.md，必须 exit 0 且不新增 E_ARCH_RATCHET*。

## 督导裁定九（先读 dispatch/DRW-0024/T02/ruling-9.md；裁定七的「review_model 不许改」作废）

1. **授权 `review_model.py` 等量替换**（净 ≤ 0，仍 617 上限）：`type=code` 的 `mode` = 注入 `prior_report`
   则 `delta`，未注入则 `baseline`；形状不合法 → `E_FIELD_OUT_OF_RANGE`，**不许**降级 baseline、不许 glob 猜。
2. **权威输入**：前报 = 调用方显式 `--prior-review <path>`（读文件算 sha256 注入）；轮次 = 账本里该任务
   `review.requested` 条数 + 1；delta_diff 哈希 = 束里的 `diff_hash`（不重算）。
3. **c3 生产接缝已落**：`dispatch/M8/tools/build_code_bundle.py` 跑门禁并把 `arch_check.exit` / `tests.exit`
   写进 `code_facts`；`review run` 只读只校验，缺键 → `E_FIELD_MISSING` 且 0 次调用，红 → 退出非 0 且 0 次调用。
   你的 c3 用临时根夹具束验这两条。
4. 额度不变：`review.py` ≤+14、`review_channel.py` ≤+18、`review_lenses.py` ≤400、`review_model.py` 净 ≤0；
   `channel_adapter.py`/`code_bundle.py` 仍不许改。

## 督导裁定十（先读 dispatch/DRW-0024/T02/ruling-10.md；裁定五/六/九里"从通道输出解析正文"的部分作废）

1. **作答是一份文件**：`review run` 在题面里给写死路径 `<log_dir>/lens-answer.json`，要求通道把三栏作答
   **写成 JSON 文件**；`execute` 恰好一次；返回后**只读那个文件**。不读 stdout、不读 last-message、
   不解析 stream-json（`thread.started`、`receipt_unverifiable` 因此都不相干）。
2. 文件缺失/不是对象/三栏不全 → **空作答** → 缺栏拒收（AC-18/c2），message 要能看出"通道没提供结构化作答"。
   **不许**静默通过，**不许**退回解析 stdout。
3. `channel_adapter.py` 仍不许改（余量 0）；`log_dir`/`prompt`/`read_only` 都是 `ExecRequest` 既有字段。
4. 假通道：`tests/review_fakes.py` 的假 Adapter 在 `execute` 里按 `request.log_dir` 写 `lens-answer.json`
   （完整/缺栏/坏 JSON 三套），返回 `ExecResult(ok=True, terminal="succeeded", exit_code=0)` 并计数。
5. c1 计数照旧：预筛绿 1 次、红 0 次；C-01 改完必须变成"计数 1、文件被读到、三栏齐、`check` 接收"。
6. 额度不变：`review.py` ≤+14、`review_channel.py` ≤+18、`review_lenses.py` ≤400、`review_model.py` 净 ≤0。

## 督导裁定十一（先读 dispatch/DRW-0024/T02/ruling-11.md）——8 项 P1 逐条口径

1. **前报只接受仓库内持久化路径** `reviews/<RV-id>.json`（不接受 JSON 片段/临时根），读字节算 sha256 注入；
   旧未结 P1 从**那个文件的字节**取，作答必须逐条处置，未处置按"仍存在"并拒收；轮次按**同一 dispatch_id**
   的 `review.requested` 条数 +1；「新 P1 落在未改行」按**文件+行区间**判，复用旧 finding id 不豁免。
2. **哈希绑定**：作答文件是评审输入材料（`input.materials` 落 path/sha256/bytes_len，`check` 重读比对）；
   `delta_diff_sha256 == 束的 diff_hash`、`prior_report_sha256 == 前报字节 sha256`，两条都在 `check` 重算，
   对不上即 stale，**不许 exit 0**；题面用的 diff 字节必须来自同一份被哈希的束材料。
3. **轮次上限与送审同一个数**（`agents_config.resolve` 读一次），不许两处各算一次。
4. **已知恒真/漏条件**：`code_facts.known_defects[]` 必须被作答逐条处置（文件+行），省略即拒收。
5. **只读组**：只允许探针 `read_only` 为真的组；探不出就拒并给 fix。报告记
   `reviewer.channel={provider,model,group_index}`，`check` 校验与实际使用的组一致，不一致即拒收。
6. **授权**迁移 `tests/test_agents_config.py:30` 的作答夹具（同裁定四口径：只改夹具与新增断言）。
7. 额度不变；自评审必须跑到 **pass / 0 findings** 再签收；`arch check` exit 0 且无新增 `E_ARCH_RATCHET*`。
8. 六条 case 与六个方法名照旧；8 项 P1 各补成对反例。

## 督导裁定十二（先读 dispatch/DRW-0024/T02/ruling-12.md）——前报两级、作答留存、只读凭据

1. **前报两级权威**（取代裁定十一第 1 条）：`reviews/<RV-id>.json`（T04 之后的正式件）**或**
   `dispatch/<drawing>/<task>/review-runs/<round>.json`（同一 `dispatch_id` 的持久化候选，你自己产）。
   两者都按字节读、`{path,sha256}` 落 `input.prior`；内联 JSON 仍不接受；旧未结 finding 必须逐条处置。
2. **哈希复验是实现缺陷**：`prior_report_sha256` 对 `input.prior.path` 当前字节重算、
   `delta_diff_sha256` 对束的 `diff_hash` 重算，任一不符 → `E_REVIEW_RECORD_STALE` 退出 2，不许有 exit 0 路径。
3. **作答必须持久化**到 `dispatch/<drawing>/<task>/review-runs/<round>/lens-answer.json`（通道直写或原子复制），
   其 path/sha256/bytes_len 落 `input.materials`，`check` 重读比对。**授权**你写 `dispatch/DRW-0024/T02/review-runs/**`，
   其余 `dispatch/` 仍禁写。
4. **只读凭据改成组声明**：group 必须声明 `read_only: true`（或 `sandbox: "read-only"`），
   `review_channel` 校验并把 `reviewer.channel={provider,model,group_index,read_only_declared:true}` 记进报告；
   未声明 → 拒并给 fix；假组声明它，另加未声明被拒的反例。
5. 其余不变：额度、六条 case、六个方法名、8 项 P1 成对反例；自评审跑到 **pass / 0 findings** 再签收；
   `arch check` exit 0 且无新增 `E_ARCH_RATCHET*`。

## 督导裁定十三（先读 dispatch/DRW-0024/T02/ruling-13.md）——两个闭集都"同行追加"

1. **只读证明**（`agents_config._GROUP_FIELDS` 同行追加 `"read_only"`，行数不变）：`review_channel` 按顺序判
   ① 组 `argv` 含 `-s read-only` / `--sandbox read-only` / `--read-only` → 可证明只读；
   ② 显式 `read_only: true`；③ 都没有 → **拒绝**并给 fix。允许 `defaults.review` 一次性声明；
   没声明的组仍拒（故意，不默认"大概只读"）。报告记 `reviewer.channel={provider,model,group_index,read_only:"argv"|"declared"}`。
2. **作答收据**（`review_schema.INPUT_FIELDS` 同行追加 `"lens_answer"`，行数不变）：形状
   `{path, sha256, bytes_len}`，指到 `dispatch/<drawing>/<task>/review-runs/<round>/lens-answer.json`；
   形状校验放 `review.py` 的 check（T04 再接管）。**`code_bundle` 的 materials 口径一字不改**（你的判断对，采纳）。
3. **本轮必须修完的 P1**：`check` 重算 `prior_report_sha256`（对 `input.prior.path` 当前字节）与
   `delta_diff_sha256`（对束的 `diff_hash`），任一不符 → `E_REVIEW_RECORD_STALE` 退出 2；
   作答持久化 + `input.lens_answer` + `check` 重读比对；只读证明 + 两条反例。
4. 写集**增加** `src/codist/agents_config.py`、`src/codist/review_schema.py`，两者**只许净 ≤0 行**追加；
   其余额度不变。做不到就 propose 给精确缺口，不许删注释/空行凑数。
5. 签收条件：六条 case + 六个方法名 + 8 项 P1 成对反例 + 自评审 **pass / 0 findings** + `arch check` exit 0。

## 督导裁定十四（先读 dispatch/DRW-0024/T02/ruling-14.md）——额度已算清，本轮必须实现

1. **撤回裁定十三第 2 条**：`input.lens_answer` **不需要**改 `review_schema.py`。
   实测 `INPUT_FIELDS`（L318）只用于必填检查（L661），`input` 子对象**没有闭集检查**（闭集只在报告顶层 L852 与 coverage L721）。
   直接把 `input.lens_answer = {path, sha256, bytes_len}` 放进去，schema 一行不改；**不要**把字段塞进 `INPUT_FIELDS`。
2. **`agents_config.py` 只差 1 行**（余量正好 1）：`_GROUP_FIELDS` 同行追加 `"read_only"`，组重建时
   `group["read_only"] = entry.get("read_only") is True`（用掉这 1 行）。证明顺序：argv 只读开关 → 声明 → 拒。
3. **`review.py` 净 ≤ 0**：把 `run` 侧 918–925 的 8 行胶水搬进 `review_lenses.py`（余量 137）成纯函数
   （`prior_binding`、`diff_text`），腾出的行写 `check` 的三件事：重算 `prior_report_sha256`、重算
   `delta_diff_sha256`（对束的 `diff_hash`）、校验 `input.lens_answer` 并重读文件比对 sha256；
   任一不符 → `E_REVIEW_RECORD_STALE` 退出 2。**review.py 最终仍 ≤2052**。
4. 额外回归的两条夹具按裁定十一第 6 条授权迁移，回执点名文件:行。
5. **本轮不要再因为额度 propose**：三处额度都已在上面算清。若仍差行，必须写成"差第几行、这段为什么
   不能搬进 review_lenses（它是否纯逻辑）"，否则视为可实现，直接实现。
6. 签收条件不变：六条 case + 六个方法名 + 8 项 P1 成对反例 + 自评审 pass / 0 findings + `arch check` exit 0。

## 督导裁定十五（先读 dispatch/DRW-0024/T02/ruling-15.md）——rev30 已注册，额度是真的了

1. **ARCH rev30 已注册**（`arch.registered` seq 394，`arch_hash=c9ed2391…`，四轮独立评审 pass 后才落账）。
   新额度（`arch/ratchet.json` 带 approval，`due=M8@2026-12-31`）：
   `review.py` 2052/**2102**、`review_model.py` 616/**647**、`review_schema.py` 976/**1016**、
   `review_channel.py` 1371/**1415**、`review_lenses.py` 386/400；`agents_config.py` 400/**400 硬限**。
   **不要再为凑行数搬代码**；`arch check` 必须 exit 0 且不新增 `E_ARCH_RATCHET*`。
2. **本轮必须清零的 5 项 P1**：① 同 dispatch 已有候选时 `--prior-review` 必填，省略即 `E_FIELD_MISSING`；
   ② `input.prior` 同时绑 `{report_sha256, answer_sha256}`，作答按字节核对；③ `check` 以实参路径为准，
   报告声明路径与实参不一致即拒；④ 每轮用**当轮束快照** `review-runs/<dispatch_id>/<round>/code-bundle.json` 复验，
   缺快照即 stale，不得回落 live 束；⑤ 候选/束快照/作答全按 `review-runs/<dispatch_id>/<round>/` 隔离。
3. 顺带可做的 P2：trace 缺失判"覆盖不可核"、arch finding 复用 id 不得换 rule、check 比"宣称 vs 实际选中组"。
4. 签收条件不变：六条 case + 六个方法名 + 8 项 P1 成对反例 + 自评审 **pass / 0 findings** + `arch check` exit 0。
