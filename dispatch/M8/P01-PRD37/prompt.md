# 任务 P01：PRD rev37 起草（requirements worker）

你是 `F:\codist`（施工链工具仓，不是产品业务仓）的 **requirements worker**。本任务只做一件事：把 `prd/PRD-0001.md` 从 **rev36 升到 rev37 草稿**，并让它通过 `codist.prd check`。

**你不签、不注册**：`prd confirm` / `prd register` 归督导，见「禁止事项」。

---

## 0. 硬规矩（违反任何一条即任务失败）

1. **已收口里程碑的老 REQ 一字不改**，唯 6 条例外：`REQ-06`、`REQ-12`、`REQ-14`、`REQ-17`、`REQ-142`、`REQ-143`。
2. **不碰受保护路径**：`ledger/**`、`arch/REGISTRY.json`、`drawings/REGISTRY.json`、`dispatch/M7B/**`、`drawings/DRW-0016.md`、`reqdiscuss/**`（本任务不写判定）。
3. **不跑**：`prd register`、`prd confirm`、`prd confirm --resign`、`git add/commit/checkout`、`unittest discover`（20 分钟，会挂死）。
4. **statement 每条 ≤ 300 字符**（硬上限，超了 `prd check` 直接拒）。目标 260–295。
5. 只改 `prd/PRD-0001.md` 与 `dispatch/M8/P01-PRD37/report.md` 两个文件。

## 1. 先读这些（按顺序，别跳）

1. `AGENTS.md`（定位、硬规矩、四条规范）
2. `reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md`（**rev2 已修订**，11 个小节 `#01`…`#11`）
3. `dispatch/M8/HANDOVER.md`（**已修订版**，§4 A1–A5 与 §6 顺序）
4. `prd/PRD-0001.md` 的机器块结构：文件第 95 行起是 ` ```codist-prd ` 围栏里的单个 JSON；`requirements` 157 条、`acceptance` 183 条、`revision: 36`。
5. `src/codist/review_schema.py` 第 48/290/314/316–324/621–651 行（`TYPES`/`MODES`/`rubric` 可选题面段/coverage 四面/`_validate_rubric`）。

## 2. 要产出的 12 条新 REQ（编号与意图已由督导定死，不许改号、不许合并）

每条都要：`origin: "user"`、`source_refs` 恰好回指它承载的那个锚点（`codist/2026-11-23-m8-worker-review-channels#NN`）、`acceptance` 指向一条新 AC（见 §4）。

| 新号 | 锚点 | statement 必须覆盖的实质（≤300 字） |
|---|---|---|
| `REQ-158` | `#02` | 架构五条护城河判据（零人工闭环与真可用、窄口平铺反过度抽象、主流简洁栈禁重复造轮子、并发量级对位、AI 施工切片友好）写进 `type=arch` 与 `code` 的 `rubric.lenses.arch` 题面；finding 必须带模块或设计点证据才能出 P1，禁止凭无证据假设要求加抽象层；不改 `REQ-134` 正文。 |
| `REQ-159` | `#04` | `type=code` 的受审对象是本地预筛生成的 `dispatch/<图>/<任务>/code-bundle.json`（受审文件哈希集 + diff 哈希 + `code_facts`）；`codist.review run --type code --artifact <它>` 是唯一签名，`--task` 只定位；改任一受审字节即 `stale`。 |
| `REQ-160` | `#06` | 新增 `codist.worker` 标准入口（`run/status/watch`），由 `codist.next` 三轴驱动；按 `requirements`/`arch`/`management`/`code` 四阶段裁剪最小权威依据包，`code` 只给账本 L1/L2 紧凑视图 + `current_task` 单任务切片，不塞整张图纸。 |
| `REQ-161` | `#06` | 派发前记录禁止写集快照（`ledger/**`、`**/REGISTRY.json`、已注册制品确认块），收尾核查零越权修改并留痕；**不设允许写集**，业务代码/拆模块/补夹具不设白名单。 |
| `REQ-162` | `#07` | 通道执行 worker 时把输出流追加落盘，并按阶段原子更新极小 `status.json`（`run_id/task_id/worker_type/channel/model/phase/self_review_round/started_at/updated_at/stream_bytes/last_activity`）；`worker status` 单查、`worker watch` 只靠 `mtime/size` 与尾部增量，禁止整文件反复解析大 JSON。 |
| `REQ-163` | `#07` | 任何终态（`ready_to_accept`/`max_rounds_reached`/`argue_pending`/`propose_pending`/`channel_deferred`/`failed`/`timed_out`）都原子写 `run/inbox/<run_id>.done.json`（终态分类、耗时、收据与报告路径、建议督导动作），并调用窄接口 `SupervisorNotifier`；默认文件信箱，可选本地命令回调，未配置为空操作不阻塞。 |
| `REQ-164` | `#08` | 账本 L1/L2 两层只读投影：`ledger view --tier 1\|2`；L1 极简当前态（目标 ≤1KB），L2 滚动聚合 override/grant/waiver、`deferred` 恢复提示、未结 `note(affects_current)` 与上轮失败摘要，结案即滚出；完全由事件与受管债务表派生，删缓存重算逐字节一致。**L3/L4 不在本条**（见 `REQ-169`）。 |
| `REQ-165` | `#08` | 跳过任务 `deferred` 增可选字段 `resume_after`（依赖任务 id）：依赖一验收即在 L1/L2 高亮提示恢复，恢复或过期后从 L2 滚出；不改 `REQ-40` 正文。 |
| `REQ-166` | `#09` | 教学三件套：派发前由权威 schema 生成合法 `.skeleton`（预填 schema 版本、上游 `id/rev/hash`、机器判定 `mode/stage`、必填空槽）；`worker/<type>.md` 升级为 ≤60 行作战卡（禁止写集红线、本阶段标准 4 步命令流、≤5 条实证坑），首段固定防带偏安全阀（与校验器冲突以校验器 `code`/`fix` 为准、同一门禁错 2 次立即 `propose`）；`doctor` 只对 `worker/*.md` 用 60 行限。 |
| `REQ-167` | `#10` | 统一配置：默认 `~/.codist/agents.json`（`CODIST_HOME` 覆盖），`<root>/.codist/agents.json` 局部覆盖；review 五类与四类 worker 共用 `{channel,provider,model,effort,project,timeout_s,priority}` + 顶层 `defaults`（1–5 组）继承 + `max_self_review_rounds`（默认 3）；账本与收据只记 `config_digest` 与命中的 `{channel,provider,model,effort}`，零密钥零本机绝对路径。 |
| `REQ-168` | `#10` | 薄通道适配器两方法协议 `probe(group)->ProbeResult` / `execute(group,request)->ExecResult`；原生收编 `agy`/`codex`/`dsh`，`custom-cli` 只允许 `{provider}/{model}/{effort}/{project}/{prompt_file}/{output_file}` 白名单占位且 `shell=False`，保留离线 `fake`；按 `priority` 串行探针锁定首组，全不可用按 `15m/1h/3h` 退避且不扣业务轮次预算；真实通道只做可选探针，默认套件用 `fake` 夹具。 |
| `REQ-169` | `#08` | 账本 L3/L4：`ledger query` 按 `--task/--object/--type/--since-seq` 检索历史与归档收据，L4 在 `stage=close` 只读汇总 P2 评审债、带期 P3、ARCH 双锚到期、`REVIEW-DEBT`、`RUN-DEBT`、教学债与未恢复 `deferred` 生成清债清单；唯一消费者是 M9 督导循环与收口轮，故归 M9。 |

**注意 `REQ-164` 与 `REQ-169` 的切分**：操作员 2026-11-23 裁决 L3/L4 随 tick 进 M9，所以四层投影按 L1/L2 与 L3/L4 拆成两条 REQ。这是本轮唯一偏离 `#11` 编号草案的地方（草案 11 条，实为 12 条），你不需要解释，照此编号即可。

## 3. 要原地修订的 6 条老 REQ（只改这几条，改完必须仍 ≤300 字）

| REQ | 现状要点（rev36） | 改成 |
|---|---|---|
| `REQ-06` | 代码类 Worker 首提 `review=pending`，等督导事后调评审 | 代码类改为轮内自审闭环后再 `submit`；**「施工串联不并行 / 依赖门槛是 `accepted`」主干一字不动**。 |
| `REQ-12` | 三遍串行 `biz → break → arch`，每遍一次 `pass.start/end`，顺序固定 | 本地零 Token 机器预筛（`code_facts`，门禁红不调 LLM）+ 单次调用三透镜结构化必答（`rubric.lenses.biz/break/arch` 缺栏拒收）+ 修后 `delta` 锁焦复审（只核旧 finding 与增量 diff）。 |
| `REQ-14` | 真值是 `reviews/<id>/review.jsonl`，`review.md` 由校验器派生 | 真值改为 `codist/review@2` 单文件 JSON 报告（64KB 上限、输入哈希绑定、`stale` 判定）；派生视图由该报告生成，评审者不手写。 |
| `REQ-17` | 校验器逐行校验 `review.jsonl`，码表 17 个 block，finding 闭集 12 个 | 校验器校验 `@2` 报告（`type=code` 与四阶段同构），保留码表 block 与 finding 闭集语义；失败不写产物。 |
| `REQ-142` | 代码类不走提交门、`reviewing` 结束前必须有 code 报告 | 轮内自审 + `max_self_review_rounds`（默认 3）+ 达上限或 `argue` 或 `propose` 立即封存转交督导；记录 `rev=k / mode=delta`。 |
| `REQ-143` | worker 不得 `waive`、不得改报告/图纸/账本 | 权限边界原文保留，补「worker 只可调评审 `run/check/status/argue`」。 |

**`source_refs` 处理**：这 6 条要在**原有 `source_refs` 之后追加**它对应的新锚点（`#05` 对应 `REQ-06/142/143`，`#03` 对应 `REQ-12`，`#04` 对应 `REQ-14/17`），否则 `codist.sources check --prd` 的「锚点→REQ 反向回指」会报 `E_SRC_REQ_UNMAPPED`。

## 4. 验收（AC）怎么改

### 4.1 原地改写这 6 条 AC（AC id 不变，`verify` 要换成能跑的目标）

| AC | 现在 | 改成 |
|---|---|---|
| `AC-18` | 三遍顺序固定、各恰好一次 | `rubric.lenses` 的 `biz/break/arch` 三栏齐全且顺序无关；缺任一栏 `review check` 拒收。 |
| `AC-19` | 架构纪律未确认时不开 pass 3 | `arch` 栏在清单未确认时硬阻塞（`BLOCK_CONFIRM_REQUIRED`），不产出 arch 栏 finding。 |
| `AC-20` | `review.jsonl` 唯一真值、seq 连续 | `@2` 单文件报告是唯一真值；`reviews/` 下不存在 `review.jsonl`。 |
| `AC-21` | 人类可读版由 jsonl 派生、删了可再生 | 派生视图由 `@2` 报告生成，删了可再生且内容一致。 |
| `AC-24` | 17 个码全部带可执行 fix | 保留码表语义，改为「`@2` 报告的码表每条带可执行 `fix`」。 |
| `AC-25` | 重复校验字节一致、失败不写 json | `@2` 报告校验两次字节一致；失败不写产物。 |

**这 6 条 AC 的 `verify`**：改用 `command` 指向 M8 即将落地的测试模块（如 `{python} -m unittest tests.test_review_lenses.ReviewLenses`），`expect_exit: 0`。测试暂时不存在只会产生 `warn E_AC_UNREACHABLE`（不阻塞），**不要为此改成 `manual`**。

### 4.2 新增 AC-184…AC-195，与 12 条新 REQ 一一对应

- 编号严格连续：`AC-184`→`REQ-158` … `AC-195`→`REQ-169`。
- 优先 `command`（`{python} -m unittest tests.test_<模块>.<类>`，`expect_exit: 0`）；一条 REQ 有正反两判据时用 `cases`（每个 case 带 `id`、`cmd`、`expect_exit`）。参照 `AC-179…AC-183` 的写法。
- **不要用 `manual`**；若某条实在只能人工判，必须同时写 `why`（为什么机器判不了）、`judge`（谁判）、`due`（到期日），否则 `E_PRD_CONTRACT_DEBT`。
- 测试模块名请用确定的、M8 一定会建的：`tests.test_worker_entry`、`tests.test_worker_status`、`tests.test_worker_notifier`、`tests.test_ledger_view`、`tests.test_agents_config`、`tests.test_channel_adapter`、`tests.test_teaching_cards`、`tests.test_arch_rubric`、`tests.test_code_bundle`、`tests.test_deferred_resume`、`tests.test_ledger_query`（M9）。

## 5. 版本记录与头部

1. `revision`: `36` → `37`。
2. 在文件第 3 行（`> 版本记录：**rev35**…`）**之前**插一行 rev37 版本记录：说明按 `reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md`（rev2）新增 `REQ-158…REQ-169`（12 条）与 `AC-184…AC-195`，原地修订 `REQ-06/12/14/17/142/143` 与 `AC-18/19/20/21/24/25`；L3/L4 拆到 `REQ-169` 归 M9 是操作员 2026-11-23 裁决；总计 169 REQ / 195 AC。
3. 「怎么读这份 PRD」的域表加一行：`| Worker 工具化与通道适配（M8） | 158–169 |`。
4. `confirmation` 块**原样不动**（由督导签署时用 `prd confirm --resign` 重算）。

## 6. 自检循环（必须做到）

```powershell
$env:PYTHONPATH='src'; $env:PYTHONIOENCODING='utf-8'
& 'C:\Users\cui\AppData\Local\Programs\Python\Python312\python.exe' -m codist.prd check prd/PRD-0001.md
```

- 只看 `"severity": "block"` 的条目。**block 必须为 0**。
- **唯一允许留下的 block 是 `E_CONFIRMATION_STALE`**（签名摘要过期，督导签署时修）。
- rev36 既有 120 条 `warn`（`E_PRD_CONTRACT_DEBT` 基线 + 3 条 `E_AC_UNREACHABLE`）会保留；新增的 `E_AC_UNREACHABLE` warn（你新写的 AC 指向尚未创建的测试）是预期的，**不用消除**。
- 改 JSON 时**用 Python 解析/回写**，保持 key 顺序与 2 空格缩进，避免把整块重排成巨大 diff；未改动的 REQ/AC 必须逐字节不变（可用 `git diff --stat` 自检：改动行数应集中在新增/修订处）。

## 7. 交付

写 `dispatch/M8/P01-PRD37/report.md`，只用下面结构：

```
# P01 回执
## 结论
（一句话：rev37 草稿完成 / 未完成）
## prd check 终态
（命令 + exit code + block 数 + 唯一剩余 block 的 code/message）
## 新增 REQ
| 新号 | 锚点 | source_refs | AC | statement 字数 |
## 删改的老 REQ
（6 条逐条：改了什么、字数、source_refs 追加了什么）
## 改写/新增 AC
（AC-18/19/20/21/24/25 各一句改法；AC-184…195 与 REQ 的映射表）
## 与需求的偏差
（没有就写「无」；有就写清哪条、为什么）
## 未决 / 需要督导裁决
（没有就写「无」）
```

回执写完就停。**不要**跑 `prd confirm`、**不要**跑 `prd register`、**不要**调评审（评审由督导发起）。
