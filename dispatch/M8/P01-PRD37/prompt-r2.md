# 任务 P01-R2：按评审 P1/P2 修 PRD rev37（requirements worker）

你上一轮交付的 rev37 草稿已被独立评审（`dispatch/M8/P01-PRD37/review-r1.json`，结论 `fail`：9×P1 + 2×P2）。督导逐条判过真伪，**11 条全部成立**，没有驳回项。本任务只做修复，不重写整份。

## 0. 硬规矩（同 P01）

- 只改 `prd/PRD-0001.md` 与 `dispatch/M8/P01-PRD37/report-r2.md`。
- 不动 `ledger/**`、`arch/REGISTRY.json`、`drawings/**`、`reqdiscuss/**`、`dispatch/M7B/**`。
- 不跑 `prd confirm` / `prd register` / `git add|commit` / `unittest discover`。
- statement ≤300 字（硬上限）。改完必须跑 `python -m codist.prd check prd/PRD-0001.md`，**block 必须为 0**（允许 `E_PRD_CONTRACT_DEBT` 与 `E_AC_UNREACHABLE` 的 warn）。
- 除下面点名的 REQ/AC，其余逐字节不变（用 Python 解析改 JSON，别重排整块）。

## 1. 要修的 11 条（对号入座，编号是评审里的 finding）

### F1 `AC-167/c7`：verify 指向的旧用例断言的是旧行为

现在 `AC-167` 的 c7 判据已改成「无有效 `@2` 报告即 submit → 拒收」，但它的 case 命令仍指向 `tests.test_worker_contract.Lifecycle.test_c7`——那个既有用例断言的是旧双轨（先 `completed`、事后补报告），**旧实现反而能通过**。

- 把 c7 的 `cmd` 改成新用例：`{python} -m unittest tests.test_worker_contract.Lifecycle.test_c7_no_valid_report_blocks_submit`
- 判据文字补一句：无有效报告时提交被拒且**不进入 `completed`**；附报告并满足提交门后才放行。

### F2 `REQ-169 / AC-195`：tier 3|4 入口没人认领

`#08` 要求 `ledger view --tier 1..4`。现在 `REQ-164` 只认 1|2，`REQ-169` 只认 L3 的 `ledger query` 与 L4 清债，**没有一条 REQ 认领 `--tier 3|4`**；AC-195 也没断言四层都能删缓存重算。

- `REQ-169` 补：`ledger view --tier 3|4` 与 L1/L2 共用同一只读投影，四层删缓存重算逐字节一致；L4 仍只在 `stage=close` 加载。
- `AC-195` 补一条 case：`--tier 3`、`--tier 4` 可调用且重算字节一致。

### F3 `REQ-160 / AC-186`：code 切片漏了关联 REQ/AC 与模块约束

`#06#c06` 明写代码输入包要含「`current_task` 单任务切片**及关联的 `REQ/AC` 与架构模块约束**」。现在只给 L1/L2 + 切片，**只给任务摘要也能过**。

- `REQ-160` 补：当前任务切片必含该任务关联的 `REQ/AC` 与所属 ARCH 模块约束。
- `AC-186` 增 case：切片里存在关联 `REQ/AC` 与模块约束，且不存在其他任务正文。

### F4 `REQ-12 / AC-18`：两个关键反例没有验收

`#03` 的判据草稿 c1（预筛红不发起通道调用）与 c3（`delta` 对未改旧行新增 P1 拒收）没有任何 AC 覆盖。

- `AC-18` 从单条 `command` 改成 `cases`，至少四案：c1 三栏齐全接收；c2 缺任一栏拒收；c3 本地预筛红时**通道调用次数为 0** 且直接报错退出；c4 `delta` 对未改动旧行新增 P1 被拒收。
- 用例指向 `tests.test_review_lenses.ReviewLenses.*`（新模块，M8 会建）。

### F5 `REQ-142 / REQ-167 / AC-193`：自审上限只验了默认值

`#05` 要求 `max_self_review_rounds` 是正整数、改配置按新 N 生效、仍有 P0/P1 时**工具拒绝第 N+1 次 `review run`** 并转交。现在只验默认 3。

- `AC-193` 增 case：非默认 N（如 2）时第 N+1 次 `run` 在调通道前被拒，并产出 `max_rounds_reached` 终态；0 与负数配置被拒。
- 这条验收可以落到 `tests.test_agents_config.AgentsConfig` 或 `tests.test_worker_contract`，任选一个确定模块，别写"A 或 B"。

### F6 `REQ-168 / AC-194`：各通道的实际调用没被复核

`#10` 明定 agy 只读评审用 `--mode plan`（`--sandbox` 不等于只读）、dsh 用独立签名会话并显式 `selectModel`；`#07#c03` 还要求 agy 结构化终态、codex/dsh 无结构化输出时按退出码 + 收据推断。

- `AC-194` 增 case（录制回放，不实调）：agy 只读走 `--mode plan`；dsh 显式钉模型；无 `--json-schema` 的通道按退出码 + 收据落终态。

### F7 `REQ-167 / AC-193`：`codist config` 入口缺失

`#10` 要求 `codist config` 完成读 / 写 / 校验 / 连通性探针；`project` 缺省 `current`，运行时解析为**当前项目根**（不是启动目录）。

- `REQ-167` 补：`codist config` 四个动作；`project=current` 按项目根解析。
- `AC-193` 增 case：临时 `CODIST_HOME` + 非项目根的启动目录下，`project` 仍解析到项目根。

### F8 `REQ-167 / #11#c09`：旧机制退役口径没落到正文

claims 对 `#11#c09` 的判定理由是「已并入 REQ-167 正文」，但正文只有"旧布局只读兼容"——**没点名 `review-reuse.json`，也没有 M9 收口期限**，无限期保留不违反机器块。

- `REQ-167` 点名：新写只认 `agents.json`；`reviewers.json`、`worker/*.json`、`review-reuse.json` 只读兼容；`review-reuse.json` 在 **M9 收口时由 `retires[]` 退役**。

### F9 `REQ-158 / AC-184`：五条护城河被扩到 `type=code`

`#02` 是**架构评审**护城河升级（叠加在 `REQ-134` 双线之上）；`#03` 给代码 `arch` 透镜的职责是对照已确认纪律与已注册 ARCH。现在强制 `type=code` 也答五条，会让单任务代码评审因项目级架构草稿问题被打 P1。

- `REQ-158` 收窄为 **`type=arch`**；另加一句：代码评审仍按 `REQ-12` 核本次改动、已确认纪律与已注册 ARCH，不套五条。
- `AC-184` 的用例名与判据同步收窄到 arch。

### F10 `REQ-163 / AC-189`（P2）：回调"恰好一次"没被断言

- `AC-189` 增：按 `run_id` 断言已配置回调**恰好执行一次**；未配置时执行 0 次且信箱仍有完整通知。

### F11 `REQ-164 / AC-190`（P2）：L1 上限与 L2 零 Token 没被断言

- `REQ-164` 补：L1 必含自审上限与当前轮次；无活跃事项时 L2 **完全缺席**（0 Token）。
- `AC-190` 增 case：普通派发夹具下 L1 含上限与轮次、无 L2；有活跃提示夹具下 L2 出现且结案后滚出。

## 2. 交付

写 `dispatch/M8/P01-PRD37/report-r2.md`：

```
# P01-R2 回执
## 结论
## prd check 终态
（exit code / block 数 / warn 数；block 必须 0）
## 11 条逐条处置
| finding | 改了哪个 REQ/AC | 怎么改 | 是否残留风险 |
## statement 字数
（所有被改 REQ 的字数，最长多少）
## 未改动的边界
（其余 REQ/AC 逐字节未变的证据：git diff --stat 或解析比对结果）
```

写完就停。
