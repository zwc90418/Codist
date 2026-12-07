# DRW-0064/T01 r8–r21 修复复发机制独立调查

> 角色：独立只读调查 worker（Claude Code / claude-fable-5-2 / high）。
> 本轮**未运行任何测试或命令**，未启动嵌套 agent，未改生产代码、测试、账本、注册表、图纸、评审报告、运行状态或 Git；只写本文件。
> 把握等级：**已证实**＝文件里直接可见；**高概率推断**＝按现有代码逐行走读得出，标明推断环节；**待验证**＝给出验证办法。凡“会失败 / 会暂停”的句子都是读码结论，不是实测。

## 1. 结论

**NO-GO。** r8–r21 共 90 条正式 finding，没有收敛趋势（baseline 轮每轮 5–10 条，P1 3–7 条）。主因不是修不住：T01 把“盖章”收归写者后，“门时、可见/物理视图、幂等查重”仍散在 15 个模块 60 多处调用点各自手写；评审每轮全量重审，逐格发现。r21 代码里仍能读出同族反例。先补“锁内事务视图 + 隐藏后缀三分法 + 写入口矩阵测试”，再跑一次官方评审并止损。

## 2. 证据与复发矩阵

### 2.1 取证范围（已证实）

| 类别 | 读了什么 |
|---|---|
| 全文 | r6 调查、`adjudication-r6.md`、`adjudication-r8..r21.md`、`repair-r8..r21.md`、`prompt.md:1-75` |
| 官方报告 | `D-ed29804…`、`D-b1ceccb…` 全文；其余 11 份只抽取了每条 finding 的 `id / lens / line / message / observation / path`，没有逐条读 `evidence` 字段 |
| 代码全文 | `ledger_time_view.py`、`ledger_store.py`、`supervisor_recovery_projection.py`、`supervisor_wake.py`、`scripts/ledger_task_event.py` |
| 代码片段 | `supervisor.py:95-400`、`supervisor_loop.py:296-370`、`closure.py:1372-1463`、`dispatch.py:505-589`、`submit.py:277-288,642-720`、`supervisor_judge.py:332-366,416-438`、`supervisor_reconcile.py:338-359`、`ledger_core.py:44-59`、`tests/test_ledger_time_view.py:30-244,2575-2614,2972-3006` 与全部测试方法名 |
| **没有逐行读** | `supervisor_authority.py`、`supervisor_adhoc.py`、`supervisor_lease.py`、`activation.py`、`grant.py`、`drawing.py`、`evidence_waiver.py`（只看了 Grep 命中行）；PRD / ARCH / 图纸原文（沿用 r6 调查 §2.1 的引用与 `prompt.md`）；`D-214…-r2.json`（r9，只看了 `adjudication-r9.md`）；`r21-compatibility.json` |

涉及未逐行读文件的结论，下文一律不标“已证实”。

### 2.2 总量与趋势（已证实）

| 轮 | 报告 | 新 finding | P1 | 受审 diff 字节 |
|---|---|---|---|---|
| r8 | D-214306 | 10 | 7 | 归一化 125,624 |
| r9 | D-214306-r2（delta） | 2（另 2 条未核销） | 4 | — |
| r10 | D-849de4 | 7 | 5 | 归一化 179,931 |
| r11 | D-efd14a | 7 | 6 | 归一化 200,858 |
| r12 | D-17d147 | 8 | 3 | 228,833 |
| r13 | D-e502bd | 5 | 4 | 276,618 |
| r14 | D-6ec838 | 7 | 4 | 302,291 |
| r15 | D-7fca4f | 6 | 4 | 341,624 |
| r16 | D-559138 | 5 | 4 | 367,157 |
| r17 | D-993d32 | 6 | 3 | 425,493 |
| r18 | D-d213ef | 6 | 5 | 465,971 |
| r19 | D-ea318c | 7 | 4 | 491,535 |
| r20 | D-b1cecc | 7 | 4 | 517,711 |
| r21 | D-ed2980 | 7 | 3 | 531,271 |

出处：各轮 `adjudication-rN.md` 的“结论”与“证据”段。合计 90 条新 finding。

三个直接可见的事实：

- **唯一收敛的一轮是 r9**：它是 delta 复核，10 条里核销 8 条，只新增 2 条（`adjudication-r9.md:5-10`）。
- **r10 起 13 份官方报告全部是 `"mode":"baseline"`、`"round":1`**（对 13 份 JSON 的 Grep 结果）。每轮换新 dispatch，评审从零重审全部 24 个路径。
- **受审 diff 从 r12 到 r21 涨了 2.3 倍**。每轮修复自身新增 2.5–5.8 万字节待审代码。

### 2.3 根因族汇总

| 族 | 含义 | 条数 | 单一所有者现状 |
|---|---|---|---|
| T1 | 一次写事务出现两个时点（锁外判门 / 二次读钟 / 派生量取自别的时点） | 30 | **否**。盖章唯一（`ledger_store.py:171-174`），门时四种取法并存，见 §3.2 |
| B | 可见前缀之外的事实被用来放行 | 4 | **否**。只有终态裁决有否决函数（`supervisor_recovery_projection.py:247-256`） |
| C | 幂等 / 查重只看可见前缀；自己写下的隐藏事件被判成漂移或被重复追加 | 3 | **否**。逐事件类型特判，见 §3.3 |
| F | 崩溃一致性：准备物、清理、journal 恢复 | 11 | 否。每条写链自管；与时间契约无直接关系 |
| I | AST 门漏报 | 12 | 形式上是（一个扫描器），但判据不可完备，见 §3.5 |
| G | 授权 / 撤销语义双所有者 | 7 | 是（`ledger_core.py:56-59`；`supervisor_authority.py` 接线未逐行复核） |
| K | 副作用顺序：阻断判定之前先跑证据 / 门禁命令，或锁内干重活 | 5 | 否 |
| E | 生效后显式 `at` 旁路 | 4 | 是（`ledger_store.py:155-158,224-230`） |
| H | 生命周期脚本旁路写入 | 4 | 是（脚本已无任何写分支，`scripts/ledger_task_event.py:35-69`） |
| J | `EventTimeError` 未转成结构化 CLI 错误 | 4 | 部分。错误类唯一（`ledger_time_view.py:14-20`），捕获逐入口手写 |
| L | 职责归属（被行数封顶挤出来的） | 2 | — |
| M | 测试自证 / 督导 bundle 遗漏 | 2 | — |
| N | 修复引入的其它行为回归 | 2 | — |

T1 + B + C 共 37 条，是 REQ-210 的本体。I 族 12 条是评审对检测器完备性的追问。F + K + L + N 共 20 条与时间契约无直接关系，多数由前一轮修复引入。

题面点名的五条不变式，对应关系如下：

| 不变式 | 现状 |
|---|---|
| 可见前缀与物理头分离 | 有概念，无入口：各处自己取 `verified_events()` 再自己切前缀 |
| 锁内门时与盖章同点 | 盖章有唯一所有者，门时没有 |
| 幂等键必须查完整物理历史 | 无所有者，逐事件类型特判 |
| 时间来源只能有一个 | 写者钟唯一，但调用方仍把 tick 的 `at` 带进锁内判断 |
| 隐藏事实只能拒绝不能解阻 | 只有终态裁决有，其余靠各自实现 |

五条是同一个缺口的五个面：**一次持锁写事务没有一个对象同时给出“门时、可见前缀、物理历史”。**

### 2.4 逐条矩阵

“为何逃过上一轮”一列，除注明外，是对照相邻两轮裁决与修复记录得出的**推断**。ID 写作 `轮/编号`，对应 §2.2 的报告。

**T1：一次写事务出现两个时点（30）**

| ID | 直接机制 | 为何逃过上一轮 |
|---|---|---|
| r8/F-01 | `dispatch.py` 派工豁免与影响门用锁外 `requested_at` | 首次正式评审；r6 只改了裁决路径 |
| r8/F-02 | runner 结束预算用墙钟、`ended` 用有效时刻，回拨得负时长 | 同上 |
| r8/F-06 | `drawing.py` 带豁免关图在锁内重读墙钟 | 同上 |
| r10/F-02 | `worker.py` 完成耗时 = 墙钟终点 − 账本起点 | r8/F-02 只修了 `dispatch.py` 的同式计算 |
| r10/F-05 | 豁免 HostRun 的 `eval_day` 取墙钟日 | r8/F-06 只换了核验时刻，派生的“日”仍来自墙钟 |
| r11/F-01 | adhoc 的 requested / started 取两个时点，探测期间回拨即拒 | r10/F-01 只修了 ended 的盖章策略 |
| r11/F-02 | closure 采集日与提交日不同源 | 首次触及 closure；与 r10/F-05 同式 |
| r11/F-03 | 新裁决在锁外、锁内各读一次注入钟 | r6 引入 `gate_time` 时保留了锁外读数 |
| r11/F-06 | 冷启动把“未到观察时刻的完成收据”当错误 | 常驻入口有延后规则，冷启动入口没有 |
| r12/F-01 | 冷启动到期判断与 ended 盖章两时点，120 秒写成 0 秒 | r11/F-06 只加了延后，没把判断挪进锁 |
| r12/F-03 | 默认钟路径仍在锁外读 `clock.utc_now()` | r11/F-03 只隔离了注入钟 |
| r13/F-01 | 常驻验收按 tick `at` 判豁免、按有效时刻追加 | 首次触及 `_advance` |
| r14/F-01 | 常驻信封时长在锁外判 | r12/F-01 修的是冷启动入口，常驻入口同式未动 |
| r14/F-02 | 收敛门锁前选事件、锁内盖章，重复阻塞 | 首次触及收敛门（CLI 与常驻守卫两个入口） |
| r14/F-04 | adhoc 只传 `now_fn` 时 Ledger 回落系统钟 | 前三轮 adhoc 用例都显式注入了 Ledger 时钟 |
| r15/F-01 | worker 收据的结束时刻 ≠ 真实 `ended.at` | **修复引入**：r14/F-01 把 ended 改成锁内盖章后，收据成了第二个时点 |
| r15/F-02 | 自定义派工用旧观察时刻复核关图 | 首次触及 `supervisor_preview.py` 写链 |
| r15/F-03 | 回拨到 requested 之前，在途轮次被判无效 | r14/F-01 只换了时长判断，绑定仍用 tick 前缀 |
| r15/F-04 | adhoc 锁内未按有效时刻复核主任务在途，双写者 | r14/F-04 只统一了钟源 |
| r16/F-01 | closure 仅凭锁外读数拒绝 | r11/F-02 只处理了“日”，没处理拒绝方向 |
| r16/F-02 | adhoc 探针后沿用旧写集 | r15/F-04 只复核了在途与预算 |
| r17/F-01 | M10C 教学复核漏传锁内时刻 | r16/F-01 改 recheck 时，里程碑字符串比较把上限关掉了 |
| r17/F-02 | 常驻验收按 tick `at` 判过期，提前 repair | r13/F-01 只补了锁内再判，锁外已判过期的分支到不了锁内 |
| r18/F-03 | 墙钟早于激活时 adhoc 误拒 | r16/F-02 把复核放进锁，前置检查仍在锁外 |
| r19/F-01 | 图纸豁免复核只比 UTC 日，不比人工记录的 `at` | r10/F-05 的修法就是“比日” |
| r19/F-02 | closure 锁外预检提前拒绝 | **修复引入**：r18/F-04 加 hold 预检时把 r16/F-01 带回来 |
| r20/F-01 | 常驻任务激活按 tick `at` 判风险关闭 | `_task_event` 是 wake 里最后一个没换门时的写点 |
| r20/F-02 | 普通人工 AC 只比日期 | r19/F-01 只修了 drawing 侧的人工记录 |
| r21/F-01 | 同一 AC 两条人工记录，状态取首条、时间取末条 | **修复引入**：r20/F-02 新增的时刻检查 |
| r21/F-06 | `closure check` 与 `confirm` 口径不同 | **修复引入**：r20/F-02 只加在 confirm 的冻结分支 |

**B：隐藏事实被用来放行（4）**

| ID | 直接机制 | 为何逃过上一轮 |
|---|---|---|
| r13/F-02 | 历史性质评审的授权窗口按倒序的原始 `at` 判 | 首次触及 `evidence_waiver.py` |
| r14/F-03 | 里程碑豁免候选取自可见前缀之外 | r13/F-02 只改了窗口判断，候选选择仍遍历物理历史 |
| r17/F-03 | 图纸注册 / 关图引用隐藏的 `waiver_seq` | r14/F-03 只修了里程碑入口，drawing 入口同式 |
| r18/F-02 | 常驻依据尚不可见的 `ended` 发终态唤醒 | `_finish_terminal` 直接用刚追加的返回值 |

**C：幂等与重入（3）**

| ID | 直接机制 | 为何逃过上一轮 |
|---|---|---|
| r19/F-03 | 冷启动对已落盘但不可见的终态再追加一次 | r18/F-02 只让常驻路径延后 |
| r21/F-02 | 常驻第二次 tick 把自己写下的隐藏 `ended` 判成漂移 | r19/F-03 只修了冷启动入口；r18 用例只 tick 一次 |
| r21/F-03 | `review.requested` 只在可见前缀查重 | 首次触及评审登记 |

**F：崩溃一致性（11）**

| ID | 直接机制 | 为何逃过上一轮 |
|---|---|---|
| r8/F-04 | pending 拒绝裁决恢复不了 | 首次评审 |
| r8/F-05 | 多事件部分落账后补写时刻与 journal 不符 | 首次评审 |
| r9/F-12 | 回拨时恢复出早于原计划的 journal | r8/F-05 修复未覆盖回拨 |
| r10/F-07 | 门禁前创建运行目录与 inflight，拒绝后不可重试 | **修复引入**：r8/F-01 把门禁挪进锁，准备物仍在锁前 |
| r12/F-06 | 首条 requested 落盘前就摘掉清理回调 | **修复引入**：r11/F-07 把基线挪出锁 |
| r13/F-04 | fsync 失败时清掉恢复材料 | **修复引入**：r12/F-06 |
| r14/F-07 | 准备失败删掉同名已有 inflight | **修复引入**：r10/F-07 |
| r15/F-06 | 轮转后空段，未持久化判断错误 | **修复引入**：r13/F-04 |
| r16/F-03 | adhoc：started 已落盘、HEAD 失败后删恢复材料 | r15/F-04 新增的回退分支 |
| r17/F-04 | adhoc：requested 已落、started 未落时清材料 | r16/F-03 只覆盖 started 已落 |
| r18/F-05 | adhoc：所有者移交失败留下不可恢复的 STARTED | r17/F-04 新增的跨进程恢复 |

`start_dispatch`（`supervisor_wake.py:371-393`）这一条链连续六轮（r10→r11→r12→r13→r14→r15），每轮的 finding 都落在上一轮的修补上。

**I：AST 门漏报（12）**

| ID | 漏报形态 | 是否有生产实例 |
|---|---|---|
| r8/F-09 | 扫描范围不含 `scripts/` | 有 |
| r11/F-04 | `max` / `min` | 有（督导两条路径） |
| r12/F-07 | `!=` / `==` | 有（裁决恢复） |
| r13/F-03 | `.days` 等派生量 | 有（`argue_overdue`） |
| r14/F-06 | `.timestamp()` 转换 | 报告未指明生产位置 |
| r15/F-05 | `for row, eff in prefix_effective_times(...)` 解包 | 否，构造的反例 |
| r16/F-05 | 局部变量再解包 | 否 |
| r17/F-05 | `list(...)` 包一层 | 否 |
| r18/F-06 | `timed[0][1]` 下标 | 否 |
| r19/F-05 | `next(...)` | 否 |
| r20/F-03 | 普通时间列表的循环变量 | 否 |
| r21/F-05 | `stamps[0]` 常量下标 | 否 |

r15 之后的 7 条都是“如果生产代码这样写，扫描器会漏”。

**G / K / E / H / J / L / M / N（30）**

| 族 | ID | 机制摘要 |
|---|---|---|
| G | r8/F-03、r10/F-04、r11/F-05、r12/F-04、r16/F-04、r17/F-06、r18/F-01 | PRD 代签的到期与撤销由裁决器自己判，与 `grant` 查询是两套实现；逐轮对齐“到期 → 对象绑定 → 十进制序号 → 撤销范围 → 倒序 → 歧义 → 有效时间” |
| K | r11/F-07、r18/F-04、r19/F-06、r20/F-04、r21/F-04 | 工作树基线在锁内采集；hold / 债务 / P1 到期的阻断判定排在证据命令或注册门禁之后；锁内重跑命令 |
| E | r8/F-07、r8/F-08、r10/F-01、r10/F-06 | 生效后入口仍传或仍接受显式 `at` |
| H | r10/F-03、r12/F-02、r19/F-04、r20/F-06 | 脚本直接写 `drawing.activated` / `task.accepted` / `task.completed` / `task.activated`，一轮禁一种 |
| J | r12/F-08、r13/F-05、r14/F-05、r19/F-07 | closure / 脚本 / `dispatch activate` / `grant list` 各自裸抛 `EventTimeError` |
| L | r20/F-07、r21/F-07 | adhoc 投影与文件指纹被塞进 `activation.py`，前者成环 |
| M | r8/F-10、r9/F-11 | 回放摘要两侧同实现自证；督导重建 bundle 漏了 `supervisor_resume.py` |
| N | r12/F-05、r20/F-05 | 生效前 adhoc 行为丢失；P1 到期后丢了 repair 唤醒 |

G 族里有一处裁决与权威冲突：r16 要求“早于 `grant.recorded` 的历史撤销不得移除授权”（`adjudication-r16.md:14`，按原始 `at`），r18 评审判它违反 AC-236 的前缀有效时间，并要求“迁移 r16 的错误期望”（`adjudication-r18.md:11`）。这两轮是题面冲突，不是施工失误。

### 2.5 轮次归因（问题 2）

| 类别 | 条数 | 依据 |
|---|---|---|
| 同一机制换位置出现 | 约 50 | T1 30 + B 4 + C 3 + H 4 + J 4 + G 中 5 条（同一双所有者问题逐属性对齐） |
| 修复引入的新缺陷 | 约 17 | F 链 9 条、T1 中标注的 4 条、L 2 条、N 2 条 |
| 检测器 / 测试覆盖不足 | 14 | I 12 + M 2 |
| 评审追问无终止判据 | 7 | I 族 r15 之后无生产实例的 7 条 |
| 题面或裁决冲突 | 2 | r16/F-04 与 r18/F-01 |
| 彼此独立的真实缺陷 | 约 10 | r8/F-04、r8/F-05、E 4 条、K 中 r11/F-07、r18/F-04、r19/F-06、r20/F-04 |

各行有重叠（T1 的 4 条、I 的 7 条两边都算），所以相加超过 90。计数是按 §2.4 归并的估计，边界条目可以有一两条出入；量级不受影响。

**修得住，但挖不完**：90 条里被同一评审线重新打开的只有 4 条（r9 的 F-04 / F-05、r12/F-03 重复 r11/F-03、r19/F-02 重复 r16/F-01）。单条修复的质量不是问题。

## 3. 根因链

### 3.1 症状

每轮官方评审 fail，baseline 轮 5–10 条 finding，其中 3–7 条 P1；连续 14 轮没有下降。

### 3.2 触发与直接原因一：盖章换了所有者，门时没换

**已证实。**

T01 之前，每个写入口用同一个调用方时刻 `at` 既判门又盖章，两者天然同点。T01 让 `Ledger.legacy_stamp()` 在生效后返回 `None`（`ledger_store.py:145-146`），写者自己盖 `max(读钟, 前驱最大 at)`（`:171-174,253-258`）。调用方手里的 `at` 对盖章失效，却仍留在它上游的全部门禁判断里。**有多少个写入口，就有多少处门时与盖章分裂。**

r6 给的补救是 `Ledger.gate_time(fallback)`（`ledger_store.py:160-162`）。它是一个取值器，不是事务：调用方要自己开锁、取门时、重取可见前缀、用它重做全部判断、再追加。五步全靠约定。当前生产代码里这套协议有四种写法并存：

| 写法 | 位置 |
|---|---|
| `store.gate_time(lambda: at)` | `supervisor_wake.py:262,298,314,344`；`supervisor.py:246,252,266,376`；`supervisor_loop.py:345`；`supervisor_adhoc.py:250,287`；`supervisor_preview.py:373`；`drawing.py:1152,1206` |
| `format_effective_at(store.write_time()) if store.monotonic_writes() else clock()` | `dispatch.py:520,579,741` |
| 直接 `ledger.write_time()` | `closure.py:1412`；`grant.py:186`；`registration_transaction.py:53`；`submit.py:569` |
| 锁外预测 `compute_write_effective_at(observed, history)` | `closure.py:1443` |

这四种在生效前语义还不一样：`gate_time` 返回调用方给的 fallback，`write_time` 每调用一次就重新读一次钟（`ledger_store.py:166-168`）。

Grep 计数：`legacy_stamp(` / `append_planned(` / `.write_time()` / `.gate_time(` / `monotonic_writes()` 在 `src/codist` 下共 **72 处命中、16 个文件**；去掉 `ledger_store.py` 自身的 8 处，是 15 个模块 64 处。这就是需要逐处满足不变式的面。

### 3.3 直接原因二：连续前缀对所有账本生效，单调盖章只对生效后生效

**已证实（机制）；后果为高概率推断。**

`visible_prefix` 对任何账本都按前缀最大值截断（`ledger_time_view.py:91-107`）。只要历史里有一条时间靠前的未来记录，或墙钟回拨到账本头之前，锁外读者（tick 的 `at`）看到的就是物理账本的一个真前缀。

于是每个写入口都多出三件必须做对的事：

1. 判定只用可见前缀，隐藏事实不得放行（B 族）；
2. 查重必须看物理历史（C 族）；
3. 自己上一次写下、现在看不见的事件，只能让本次“原地等”，不能判成漂移，也不能再写一遍（C 族）。

现状是逐事件类型打补丁。`supervisor_wake.py` 一个文件里就有三处互不相干的特判：

| 位置 | 只管哪种事件 |
|---|---|
| `:266-267` 与 `:360` 的 `terminal_replay` / `row is not ended` | `dispatch.ended`（r21/F-02 的修法） |
| `:326-332`，注释“A pre-existing hidden request can only defer” | `review.requested`（r21/F-03 的修法） |
| `:353-361` 其余分支 | 其它相关事件一律按漂移抛错 |

别处还有：`supervisor_reconcile.py:344-349` 的 `closed_on_disk`（r19/F-03）、`supervisor_recovery_projection.py:247-256`（r6）、`closure.py:1426`、`submit.py:667-679` 的 `current=` 参数、`supervisor.py:377` 的头序号比较。**至少八处各写各的“物理后缀怎么办”。**

### 3.4 直接原因三：行数封顶把修补挤成新缺陷

**已证实（事实）；因果为高概率推断。**

`supervisor.py`、`supervisor_wake.py`、`supervisor_loop.py`、`supervisor_authority.py`、`supervisor_adhoc.py`、`supervisor_lease.py`、`supervisor_preview.py`、`supervisor_reconcile.py` 当前都是**恰好 400 行**（Grep 行计数）。净增 ≤0 的约束下，每条修复只有两条路：

- 把多条语句压进一行。`supervisor.py:252` 一行里有读门时、取前缀、选可见段、求裁决四件事。这种代码评审难读，改一处容易碰坏邻居。
- 把代码搬到有余量的模块。记录在案的三次：争议折叠搬进 `supervisor_resume.py`（`repair-r11.md:15`）；待办任务预览读取搬进 `activation.py`（`repair-r16.md:8`），四轮后成了 r20/F-07 的导入环；文件指纹交接搬进 `activation.py`（`repair-r18.md:11`），三轮后成了 r21/F-07。

### 3.5 为什么门禁、测试、评审没拦住

| 环节 | 现状 | 证据 |
|---|---|---|
| 证据命令 C-01–C-08 | 全是定向 unittest。C-05 只断言“冷启 / 常驻 / 裁决**读到**同一前缀”，没有一条断言“写入口的门时 = 盖章” | `prompt.md:62-69` |
| 回归测试 | 一条 finding 一个用例，方法名直接带轮次：`test_r15_…` 到 `test_r21_…` 共 40 个。每个用例只钉住一个入口、一种时序、调用一次 | `tests/test_ledger_time_view.py:1898-3219` 的方法名清单 |
| 重入 | r18 的屏障用例原先只 tick 一次就跳到屏障时刻；r21 才补第二次 tick，而且只补了 `ended` 这一种事件 | `tests/test_ledger_time_view.py:2598-2611` |
| 更广的兼容组 | 四组仍有 38 项失败（常驻 28、临时派工 2、收口 5、扩展对齐 3）。每轮只和**上一轮**比“无新增”，从未对 T01 之前的基线归因 | `repair-r21.md:15`；`repair-r17.md:18-24`；`repair-r15.md:18`（当时是 80 条） |
| AST 门 | 约 180 行手写的语法污点追踪，追的是“比较表达式里有没有时间值”。它量不到“门时从哪来”，自身也不可能完备 | `tests/test_ledger_time_view.py:90-233` |
| 评审方式 | 每轮 baseline、round 1、全量 24 路径。没有“上一轮 finding 已核销、本轮只看增量”的收敛口径 | §2.2 |
| bundle 门 | 每轮 `tests.exit=0`、`arch_check.exit=0`，评审照样 fail。门禁只证明已知格子没退化 | `adjudication-r10.md:31` 及各轮报告 `diff` 段 |

一句话：**完工判据是“已知反例都绿”，而缺陷空间是“写入口 × 时序条件”的整张表。** 评审每轮从表里再抽 5–7 格。

## 4. r6 调查未止住复发的机制

三个原因都有，按分量排序：

**(1) 调查结论正确但只覆盖了一条路径。**

r6 调查的输入是 C-06 的 54 项失败，全部在督导终态裁决路径上。它提出的三条规则（前缀只管折叠、物理后缀只做否决、生效后门时取锁内）是对的，但落成了点修：否决函数只接进 `supervisor_authority.py`，`gate_time` 只要求换 `supervisor.py` 两处（r6 调查 §5.1 第 3、4 点，`adjudication-r6.md:19-20`）。报告自己写明了边界：

- §4.2：“未被 C-06 覆盖（C-06 夹具都在生效前）”；
- §8：“普通（非终态）裁决对隐藏后缀没有否决层……本轮不扩范围”。

它没有做的一件事是**盘点全部写入口**。r8 第一次正式评审立刻在 `dispatch.py`、`drawing.py` 找到 3 条 T1，之后同一规则按“dispatch → adhoc / worker / drawing → closure → loop → wake → preview → evidence_waiver”逐模块重演。

**(2) 施工迁移是机械替换。**

`prompt.md:30` 要求“调用方不得继续传外生 `at`；遗漏一条即未完成”。施工照做了：把 `at=` 换成 `legacy_stamp(...)`。但“不再传 `at`”只解决盖章，解决不了“判门用的还是那个 `at`”。这层耦合在迁移前是隐含的，没有任何一条指令点破它。

**(3) 后续修复引入新耦合。** 见 §3.4 与 §2.4 里标“修复引入”的约 17 条。

**r6 方案需要补强的关键点，只有三个：**

| 编号 | 补强 | 对应现在的缺口 |
|---|---|---|
| K1 | `gate_time` 从“取值器”升级为**锁内事务视图**：一次调用同时给出门时、可见前缀、物理历史。锁内判定只吃这个三元组 | §3.2 的四种写法 |
| K2 | 物理后缀的处理从“终态裁决专用的否决”推广为**所有写入口共用的三分法**：无关 → 放行；本次要写的同键事实已在后缀 → 零追加原地等；其它相关事实 → 否决 | §3.3 的八处特判 |
| K3 | 完工判据从“逐 finding 回归”换成**写入口登记表 × 时序条件矩阵** | §3.5 |

## 5. r21 当前残留风险

### 5.1 已证实（读码直接可见；未执行）

**R-01：AST 门仍有至少五种漏报形态。**

按 `tests/test_ledger_time_view.py:97-136` 的 `time_value` 逐分支走读：

| 写法 | 为什么不报 |
|---|---|
| `stamps[i] > cutoff`（变量下标） | 下标分支只认字符串常量、整数常量、负整数常量（`:101-106`） |
| `sorted(stamps)[-1] > cutoff` | `indexed_time` 的调用分支只认 `list` / `tuple`（`:146`） |
| `first, last = stamps` 之后比较 `first` | `_bindings` 只在右侧是字面量元组或列表时解包（`:85-87`） |
| `grant.expires_at > now`（属性访问） | 属性分支只认 `.days` / `.seconds` / `.microseconds`（`:121`） |
| `def later(a, b): return a > b`，调用处传事件时间 | 每个作用域的名字集合从空开始（`:191`），形参不带标记；调用名 `later` 不在 `:227` 的集合里 |

最后一种是结构性的：扫描器不做跨函数追踪，任何“把时间当参数传进一个比较函数”的写法都不可见。r21/F-05 的报告已经提到“形参 cutoff 也不在时间名称集合中”。这一族按现有做法**不会收敛**。

**R-02：38 项更广兼容失败没有归因。**

`repair-r21.md:15` 记录四组仍退出 1。逐轮记录只证明“失败清单与上一轮相同”。它们是 T01 语义迁移带来的旧断言（类似 r6 的 A 类 40 项），还是真实缺陷，没有人分过类。其中 28 项在常驻督导组，正是 finding 最密的模块；r6 调查 §8 写明 `tests/test_supervisor_wake.py` 是 T01 禁改路径。`prompt.md:71` 说督导会“复跑更广门禁”，所以即使评审通过，受理时也会撞上。

**R-03：门时四种取法并存。** 见 §3.2。它本身不是缺陷，是下一批 T1 的来源。

### 5.2 高概率推断

推断环节都是“按现有代码走读，未执行”。

**R-04：常驻任务激活重入，被自己写下的 `task.activated` 判成漂移。**

- 触发序列：账本头的有效时间晚于墙钟（生效前有一条未来时间的无关备注，或生效后墙钟回拨）。第一次 tick 走 `supervisor_wake.py:156` 写下 `task.activated`，它落在屏障之后，对墙钟不可见。第二次 tick 的可见前缀不变，任务仍是 pending，再次进入 `:156`。
- 走读：`_task_event`（`:342-346`）→ `_verify_no_drift_check`（`:350-362`）。`current` 取物理历史（`:353`）；后缀里那条 `task.activated` 不在 `ev_seqs` 里；`supervisor_judge.ledger_drift` 对 `task.*` 且 `object.id == target` 返回真（`supervisor_judge.py:432`）；`:361` 抛 `relevant ledger drift`；`tick()` 捕获后发 `WAKE_INVALID` 暂停（`:106-111`）。
- 错误结果：本该“原地等到可见”的任务变成等待人工处理。与 r21/F-02 是同一个错，换成了另一种事件。
- 现有用例只调用一次（`tests/test_ledger_time_view.py:3002`），没有覆盖。

**R-05：常驻 `task.completed` / `task.accepted` 重入，先重跑门禁再暂停。**

- 触发序列：requested / started / ended 都可见，其后有屏障。第一次 tick 走 `_advance`，在 `:324` 或 `:339` 写下任务事件，不可见。第二次 tick 里 attempt 仍是 active，再次进入 `_advance`。
- 走读：`:305-312` 先把注册门禁全部再执行一遍并写 `supervisor.gate.executed`；然后 `:315` 的漂移检查命中隐藏的 `task.completed`，抛错，`WAKE_INVALID`。
- 错误结果：门禁命令重复执行，随后误暂停。同时沾 C 族与 K 族。

**R-06：四个督导子命令遇到无时区历史记录时退出 3、无错误码。**

- `supervisor.py:304-305`（pause）、`:313-314`（adhoc）、`:337-338`（handover）都是先接结构化错误、再接 `(OSError, ValueError, RuntimeError)` 并 `return 3`；`:361`（queue）转成 `system_error`。`EventTimeError` 是 `ValueError` 的子类（`ledger_time_view.py:14`），会落进后一个分支。
- 推断环节：这些命令内部确实会裸调 `visible_prefix`（`supervisor_adhoc.py:240` 是；handover / queue 的内部路径未逐行确认）。
- 与 J 族四条同式。真实账本没有无时区记录（r6 调查 E-26），实际影响为零，但评审已经为这一族开过四次 P2。

### 5.3 待验证

| 编号 | 怀疑点 | 位置 | 验证办法 |
|---|---|---|---|
| R-07 | `_drawing_closed_reason` 读的是物理历史。隐藏的 `drawing.reopened` 能让它返回“未收口”，属于隐藏事实放行 | `dispatch.py:539-553`；调用点 `supervisor_wake.py:385` | 生效前夹具：`closed` 可见 → 未来备注 → `reopened`。墙钟在屏障前走 `dispatch` 正式入口，看是否被上游拦住 |
| R-08 | 冷重启后，隐藏的 requested / started 不算孤儿，第一个 tick 可能对同一任务再派一次 | `supervisor_loop.py:336`（孤儿只在可见前缀里找）；`supervisor_wake.py:164,384-391` | 同类夹具下先 `start_dispatch`，再新建 `WakeService` 走 `_reconcile_startup` + `tick`，断言没有第二条 `dispatch.requested` |
| R-09 | 静默回收与超时回收的 `ended` 用 `append_planned` 盖锁内时刻，但预算结算与 stall 计数仍用 tick 的 `at` | `supervisor_wake.py:235-237,240-242` | 生效后夹具，回拨到 `started.at` 之前触发回收，核对 `budget.json` 与 `ended.at` 是否自洽 |
| R-10 | 文件指纹交接现在放在 `supervisor_lease.py:48`。评审要求的是“adhoc / 恢复职责模块”，可能再开一条 R16 的 P3 | `repair-r21.md:13` | 对照 ARCH 的模块职责表 |
| R-11 | `grant.py:186`、`submit.py:569`、`registration_transaction.py:53` 在生效前调用 `write_time()` 会新读一次钟，是否与随后的盖章同值 | 见左 | 生效前夹具注入计数时钟，断言同一把锁内读钟次数与事件 `at` |

## 6. 方案 A / B 与推荐

### 6.1 GO / NO-GO

**NO-GO，不要直接跑官方 HostReview。** 三条理由，都可复核：

1. 13 轮 baseline 评审的发现率是平的（§2.2），没有任何迹象表明第 14 轮会不同。
2. r21 的两条 P1 修法（`ended`、`review.requested`）是按事件类型加特判（§3.3）。同一个错在 `task.activated` / `task.completed` / `task.accepted` 上仍可读出（R-04、R-05）。评审惯用的手法正是拿上一轮夹具换一种事件再走一遍。
3. 38 项兼容失败未归因（R-02）。评审通过也过不了受理。

### 6.2 方案 A（推荐）：在现有模块内补一个事务视图和一个三分法

**做三件事，不新增模块：**

1. **锁内事务视图。** `Ledger` 加一个方法，一次返回 `(门时, 可见前缀, 物理历史)`。生效后门时就是本把锁的盖章时刻；生效前才用调用方给的 fallback。约定：锁内判定只吃这个三元组，不再把 tick 的 `at` 带进锁。
2. **隐藏后缀三分法。** `ledger_time_view.py` 加一个纯函数，只比较 seq：
   - 后缀里已有“本次要写的同键事实” → `defer`：零追加，返回 in_flight，不暂停；
   - 否则后缀里有相关事实 → `veto`；
   - 否则 → `clear`。

   “同键”和“相关”两个谓词由调用方传入。`defer` 优先于 `veto`：什么都不写永远安全。
3. **写入口登记表 + 矩阵测试。** 把“已知反例都绿”换成“表里每一格都绿”，见 §8。

代价：

- 生产代码净改动小（见 §7），但要碰 `supervisor_wake.py` 的漂移检查，这是 finding 最密的函数。
- 矩阵测试是主要工作量，全在不封顶的测试文件里。
- 不能保证评审一轮就过。它保证的是：T1 / B / C 三族从“无限抽格”变成“有限表格”，下一次 fail 时能判断是表不全还是判据错。

### 6.3 方案 B：拆任务

把 T01 拆成“纯域模块 + 写者 + 恢复投影”（C-01–C-06 的本体）和按子系统分批的写链迁移（派工与 adhoc / 收口与图纸与豁免 / 常驻与冷启动），各自评审。

- 好处：每次受审面小，评审能收敛；F / K 这类与时间契约无关的发现不再绑在 T01 上。
- 代价：要升图（DRW-0064 rev4），而 `prompt.md:3` 写的是“原子交付”，`prompt.md:30` 写的是“遗漏一条即未完成”，需要操作员改口径；生效点 seq 1898 已经落在真实账本上（`prompt.md:9`），拆分期间工作区代码与已生效边界的关系要重新说明；现有 53 万字节 diff 要重新切 bundle。
- 这条路超出了“落在现有 53 条写集内”的约束。

### 6.4 推荐

**先 A，B 作为止损后路。** A 的投入小、在约束内、且即使之后转 B，事务视图与矩阵测试也都用得上。转 B 的触发条件见 §9。

### 6.5 需要督导裁决的四件事（不是代码）

| 编号 | 问题 | 建议 |
|---|---|---|
| D-1 | AC-236/c3 的 AST 门以什么为完备判据 | 改为“源点封闭”：非所有者模块里把事件时间字段解析成可比较值的调用点，逐条登记、钉死数量；现有汇点扫描留作辅助。没有生产实例的语法形态不再逐条修。**这比现状更严，不是放宽**；c3 原文在 `prd/PRD-0001.md:7169` 起，我只核对了 `prompt.md:33` 的转述，请裁决前对一遍原文 |
| D-2 | F / K 族（崩溃一致性、副作用顺序）是否属于 T01 | 建议登记为独立缺陷，另图处理；T01 只保证“没有比改动前更差” |
| D-3 | 38 项兼容失败 | 先对 T01 之前的基线（`2246982d`）分类成“语义迁移”与“真实缺陷”；前者涉及禁改测试文件，需要裁决迁移口径 |
| D-4 | 下一次官方评审的方式 | 如工具支持，同一 dispatch 走增量复核，核销 r21 的 7 条并只审增量；r9 是唯一这样做的一轮，也是唯一收敛的一轮。工具是否支持未核实 |

## 7. 文件级修补计划与行数预算

当前行数来自 Grep 计数。预算是估计，施工时以 `arch check` 为准。

| 步 | 文件 | 改动 | 行数 |
|---|---|---|---|
| 1 | `src/codist/ledger_time_view.py` | 新增纯函数 `classify_suffix(physical, visible, *, relevant, same_write)`，约 10 行；只比较 seq，不触 AST 门 | 168 → 约 180，上限 400 |
| 2 | `src/codist/ledger_store.py` | 新增 `gate_view(fallback)`，约 6 行，返回门时、可见前缀、物理历史 | 411 → 约 417，上限 423，不需要棘轮 |
| 3 | `src/codist/supervisor_wake.py` | `_verify_no_drift_check` 增加 `same_write` 谓词并改用 `classify_suffix`；`_task_event` 与 `_advance` 的三个任务事件传入各自的同键谓词，`defer` 时返回 in_flight；删掉 `:266-267`、`:326-332`、`:360` 三处按事件类型的特判，改走同一入口 | 400 → ≤400。三处特判合并后应有余量；**待施工核实** |
| 4 | `src/codist/supervisor_reconcile.py` | `plan_startup` 的 `closed_on_disk` 改由 `classify_suffix` 得出 | 400 → ≤400 |
| 5 | `src/codist/supervisor_recovery_projection.py` | `terminal_suffix_conflicts` 内部改调 `classify_suffix`，对外签名与错误面不变 | 283 → 约 283 |
| 6 | `src/codist/dispatch.py` | `:520,579,741` 三处写法统一成 `store.gate_view(...)` 的门时；`_drawing_closed_reason` 是否改读可见前缀取决于 R-07 的验证结果 | 净增 ≤0 |
| 7 | `src/codist/closure.py`、`grant.py`、`submit.py`、`registration_transaction.py` | 直接调 `write_time()` 的四处改经 `gate_view`，消除生效前二次读钟的差异 | 各净增 ≤0 |
| 8 | `src/codist/supervisor.py` | `:304-305,313-314,337-338` 的 except 元组把 `EventTimeError` 提到结构化分支（R-06）。只改元组，不加行 | 400 → 400 |
| 9 | `tests/test_ledger_time_view.py` | 登记表、矩阵测试、重入测试、源点登记测试（§8） | 不限 |

顺序要求：先做第 9 步里的矩阵与重入用例并确认它们在 r21 代码上**红**（R-04、R-05 应当失败），再做 1–8。这一步同时验证 §5.2 的推断；如果它们不红，说明我的走读有误，应当先回头核对再动生产代码。

所有文件都在 `prompt.md:43-48` 列出的写集内。不新建模块，不碰禁改路径。`closure.py`、`dispatch.py`、`submit.py`、`drawing.py` 的封顶基线我没有核对（`arch/ratchet.json`），按净增 ≤0 处理。

## 8. 必须新增 / 保留的测试与验证命令

### 8.1 必须保留

- C-06 的 **90 个方法**，一个不少，不得出现 skipped / expected failures。
- r6 的三条并发反例及其零追加、日志与账本字节不变断言。
- r8–r21 已有的全部定向回归（`tests/test_ledger_time_view.py` 现有方法）。它们成为矩阵的子集，不删。
- r6 调查 §5.4 的公开错误面断言。

### 8.2 必须新增

| 用例 | 断言什么 | 对应不变式 |
|---|---|---|
| `test_every_ledger_write_site_is_registered` | 用 AST 枚举 `src/codist` 与 `scripts` 下所有 `legacy_stamp(` / `append_planned(` / `.write_time()` / `.gate_time(` / `.gate_view(` 调用点，逐个要求出现在登记表里；多一处少一处都失败 | 盘点完备（K3） |
| `test_write_paths_share_gate_view_invariants` | 表驱动。行是登记表里的写入口，列是四种时序：生效后墙钟回拨、生效前历史屏障、同一截止点重入、锁外准备期间另一写者推进账本头。每格断言：锁内读钟至多一次、锁外零次；本次追加的每条事件 `at` 等于门时；被拒时账本与 HEAD 字节不变 | 门时 = 盖章；时间来源唯一 |
| `test_hidden_own_write_defers_on_reentry` | 对 `task.activated`、`task.completed`、`task.accepted`、`dispatch.ended`、`review.requested`、`task.blocked` 各做一次“写入后不可见、同一截止点再进入”：第二次零追加、无暂停包、门禁命令调用次数为零；屏障可见后沿原事件继续 | 幂等查物理历史；隐藏的同键事实只能延后 |
| `test_hidden_facts_never_unblock` | 对每个带放行判断的入口：把放行所需的事实（豁免、重开、关闭备注、授权）放在屏障之后，断言屏障前拒绝且零追加，屏障时刻通过 | 隐藏事实只拒绝不解阻 |
| `test_event_time_sources_are_registered` | 非所有者模块里把事件时间字段解析成 `datetime` 的调用点逐条登记并钉数（取决于 D-1 的裁决） | AST 源点封闭 |

第一轮矩阵至少覆盖出过 finding 的入口：`supervisor_wake`（消费终态、静默回收、超时回收、完成、评审登记、受理、任务激活、派工启动）、`supervisor_loop`（启动对账）、`supervisor`（裁决、收敛门两个入口）、`supervisor_adhoc`（启动、两种收尾）、`supervisor_preview`（自定义派工）、`dispatch`（请求、结束、延后）、`closure`（confirm）、`drawing`（注册、关图、登记豁免）。

### 8.3 验证命令

解释器与环境沿用 `prompt.md:60`（`PYTHONPATH=src;.`、`PYTHONDONTWRITEBYTECODE=1`）。**以下命令本轮均未执行。**

1. 先红后绿（只加测试、不改生产代码时）：
   `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_hidden_own_write_defers_on_reentry`
   期望退出 1，失败点是 `task.activated` / `task.completed` / `task.accepted` 三个子用例的断言，不是导入错误。
2. 步 1–8 之后同一命令期望退出 0。
3. `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_every_ledger_write_site_is_registered tests.test_ledger_time_view.LedgerTimeView.test_write_paths_share_gate_view_invariants tests.test_ledger_time_view.LedgerTimeView.test_hidden_facts_never_unblock` → 退出 0。
4. C-06 原命令：`{python} -m unittest tests.test_supervisor_recovery_projection tests.test_supervisor_recovery_boundaries tests.test_supervisor_resume` → 退出 0，输出 `Ran 90 tests`，无 skipped。
5. C-01–C-05、C-07、C-08 按 `prompt.md:62-69` 原命令。
6. `{python} -m codist.arch check`（或督导惯用的等价入口）：八个 400 行文件未增，`ledger_store.py` ≤423，无函数超 150 行。
7. 兼容组归因（D-3）：按 `run/workers/f135b9bc945c486fb0b05d8ffe2a8de5/r21-compatibility.json` 列出的四组命令，分别在当前工作树与 `2246982d` 的只读导出上各跑一次，逐用例对照。该 JSON 我没有读，分组命令以它为准。

### 8.4 怎么证明不是又一次换位置修补

四条，都可执行：

- **删得掉特判**：步 3 完成后，`supervisor_wake.py` 里不再有 `terminal_replay` 参数，也不再有 `visible[-1]["seq"] < request["seq"] <= physical_head` 这类按事件类型写的判断。Grep 这两个串应为零命中。
- **登记表闭合**：`test_every_ledger_write_site_is_registered` 让“新增一个写入口却没进矩阵”直接变红。
- **变异自查**（worker 本地做，不入库）：把 `classify_suffix` 临时改成恒返回 `clear`，重入与隐藏事实两组用例必须变红；把 `gate_view` 的门时临时改成恒返回 fallback，矩阵的生效后回拨一列必须变红。
- **预测先行**：命令 1 在 r21 代码上必须先红。它红，说明矩阵抓得到评审还没提的同族缺陷；它不红，说明本报告 §5.2 的推断不成立，停下来重新核对。

## 9. 风险、不做事项与止损条件

### 9.1 风险

- §5.2 是读码推断。`supervisor_judge.resident_attempts` 我只读了开头，`can_settle` 在“任务事件隐藏、终态可见”时是否为真没有逐行确认；R-05 依赖这一环。§8.3 命令 1 就是验证办法。
- 步 3 改的是全仓 finding 最密的函数。合并三处特判时最容易丢的是风险备注那一支（`supervisor_wake.py:359-361` 的 `closed_at_tick`），`test_r20_task_activation_uses_locked_risk_visibility` 必须原样通过。
- 方案 A 不处理 F / K 族。若 D-2 裁决它们仍属 T01，下一轮评审大概率还会在 `start_dispatch` 与 adhoc 的清理协议上开 P1，方案 A 对此没有帮助。
- 方案 A 不缩小受审面。baseline 评审仍然面对 50 万字节以上的 diff；D-4 不落实的话，收敛只能靠 P1 族被矩阵封住。
- 生效后只要账本头的有效时间晚于墙钟，常驻督导的每一步写入对自己都不可见，要等墙钟追上才继续。这是 AC-236/c4 的定义性结果，属于活性问题；本方案只保证它“安静地等”，不保证它“不等”。

### 9.2 不做

- 不放宽 AC-236，不改 C-01–C-08 的命令与退出码，不删用例，不加 skip / expectedFailure。
- 不加 force、环境变量或测试开关；生效边界只认真实的 `drawing.activated`。
- 不恢复 `commit_time` 推高或 `_timed_events`；三分法只比较 seq。
- 不改 T01 禁改路径，不改 `tests/test_supervisor_wake.py`。
- 不为 AST 门继续追加语法形态分支。
- 不在 T01 内继续修 `start_dispatch` / adhoc 的崩溃一致性，除非 D-2 裁决要求。
- 不新建模块；行数靠合并特判腾出，不靠把语句压进一行或搬去无关模块。

### 9.3 止损条件

方案 A 完成、§8.3 全绿、D-1–D-3 有裁决之后，**只跑一次**官方 HostReview。结果按下表处理，不再开“逐条修复”的新轮次：

| 下一次评审的结果 | 含义 | 动作 |
|---|---|---|
| 无 P1 | 收敛 | 进入受理流程 |
| 有 P1，属 T1 / B / C 族，且落在登记表**已覆盖**的入口与时序上 | 矩阵判据本身无效 | 停止修补，转方案 B，请操作员决定升图 |
| 有 P1，属 T1 / B / C 族，落在登记表**未覆盖**的入口或时序上 | 盘点不全 | 补登记并补齐该行全部四列，仅此一次；再出现同类即转方案 B |
| P1 全部属 F / K / L 族 | 与 REQ-210 无直接关系 | 交督导按 D-2 裁决，不在 T01 内继续修 |
| 仅 AST 汇点形态类 P2 | 无终止判据的追问 | 按 D-1 口径处理，不逐条修 |
