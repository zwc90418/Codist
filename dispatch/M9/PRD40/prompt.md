# M9-PRD40：按独立评审把 M9 需求改成 PRD rev40（编号不变，只改新条款）

你是本仓施工 worker。**只改 `prd/PRD-0001.md`**，把 rev39 被独立评审打回的 10 条 REQ 与 10 条 AC 改对。
不 Git、不跑全量套件、不碰 `src/ tests/ arch/ drawings/ reviews/ reqdiscuss/ docs/`。

## 必读（先读再改，别凭记忆）

1. `dispatch/M9/REVIEW-PRD39/astra-r1.md`（评审原文，22 条 findings，含 `path` 指向机器块 JSON path）
2. `dispatch/M9/REVIEW-PRD39/VERDICT.md`（督导裁定 + 每条改法方向，**冲突时以它为准**）
3. 以下既有条款原文（`prd/PRD-0001.md` 机器块里搜 `req_id`/`ac_id`）：
   `REQ-08`、`REQ-11`、`REQ-38`、`REQ-39`、`REQ-72`、`REQ-140`、`REQ-141`、`REQ-142`、`REQ-149`、`REQ-160`、
   `AC-13`、`AC-45`、`AC-17`。

## 要做的事

### 1. 升版

`"revision": 39 → 40`；版本记录区最前加一行：
`> 版本记录：**rev40**（2026-11-25）按 astra r1 独立评审（fail，P0=5/P1=16/P2=1，dispatch/M9/REVIEW-PRD39/astra-r1.md）修正 M9 的 REQ-172…REQ-181 与 AC-198…AC-207：消除与 REQ-08/38/72/142 的冲突、补齐 criterion 与 cases 的一一对应；REQ 编号与 M1–M8 条款不变。`

### 2. 五条 P0 的具体改法（**照做**，别自己发明）

- **P0-1（REQ-172 中断与 attempts）**：先读 `src/codist/ledger_shapes.py` 里 `dispatch.ended` 的字段与
  `src/codist/flow_model.py`/`closure_model.py` 里 attempts/退避的 fold 规则。然后二选一（在报告里写清选了哪条、为什么）：
  - (a) 若 `dispatch.ended` 已有可承载"不计入失败/退避"的字段 → REQ-172 写明该字段与 fold 分支；
  - (b) 若没有 → REQ-172 写明"补 `dispatch.ended{outcome:"supervisor_interrupted"}`，并在**同一事件的既有字段**上
        让 fold 只结清在途、不计连续失败"，同时把"需要给 fold 加一条分支"写进 REQ 的验收 case。
  **无论哪条：不得改写 REQ-08 的正文**，只能在 REQ-172 里显式引用它并说明新终态如何与它共存。
- **P0-2（AC-200 c1）**：criterion 改为「c1 一个 tick 内识别 `.done.json` 并推进**首个合法动作**，验收与派工分 tick 依序，
  全程 0 次 Agent 督导调用」；cases 的 `expect` 同步改，别留"一个 tick 内完成验收并派发下一任务"这种话。
- **P0-3（REQ-174 状态链）**：改为「复用轮内既有 `@2` 报告，沿 `reviewing → accepted` 推进；本 REQ 只免除**新增评审调用**，
  不免除状态链」；AC-200 加一条断言"事件序列含 `reviewing` 且无新的 `review.requested`"。
- **P0-4（REQ-178 与 REQ-38）**：加显式例外句：「已授权的 `repair` 图纸修订按 `REQ-38` 由督导执笔，属本条"不写制品正文"的
  唯一例外，仍受冻结字段、改图预算与 `capability_ref` 约束」。
- **P0-5（REQ-178 与 REQ-72）**：改为「校验器只核授权串形状（`^operator@[^:\s]+:\S.*$`）与账本一致性，
  与 `REQ-72` 同口径；授权范围与有效期由督导纪律 + 事后审计承担，**不新增机器强制校验**」。

### 3. 16 条 P1 的改法（逐条对照 `astra-r1.md` 的 `fix`，落到 `criterion` 与 `cases`）

每条都要做到「criterion 列的 c1…cN 与 cases 的 id 一一对应，不多不少」。特别注意：
- `AC-198` 补 c3（空转零账本写入 + 心跳节流 + `ops.jsonl` 轮转 + `logs --tail/--since/--level`）。
- `AC-199` 补 c4（有阶段委派 → 推到施工；无委派 → 停在 `BLOCK_CONFIRM_REQUIRED`）；`REQ-173` 补"队列耗尽且覆盖
  里程碑全部 REQ 才进 `stage=close`"的两条路径。
- `AC-200` 补 DSH Push 成功 / Push 失败退回 Pull 并记 `ops.jsonl` / 非 DSH 宿主不尝试 Push。
- `AC-201` 补"非法三轴被拒"与"被削弱的禁写集被拒"。
- `AC-202` 补失联安全垫三态（只过宽限 / 只到 `timeout_s` / 两者均满足且无人响应）。
- `AC-203` 补 `stage=close` 触发；断言 `-NN` 递增、在途轮未收尾时无文件、worker 写该目录被拒。
- `AC-204` c2 改成"裁决后从账本重建 L1–L4 并一致"；c3 把"冒充评审"与"越权写业务文件"拆成两条 case。
- `AC-205` 区分"累计 K 次"与"连续 K 次"（用含一次收敛的间隔序列），并单列 `BLOCK_AMEND_BUDGET` 停机。
- `AC-206` 补"同一 session 混绑第二个项目被拒"与"未经授权 `--takeover` 被拒"。
- `AC-207` 延长到"临时任务结束 → 确认前主队列不动 → 确认后只恢复原图与下一合法任务一次"。
- `REQ-172` 补第三态（无信封但子进程仍活：不结算也不重复派工）。
- `REQ-176` 的 `task_budget_s` 合法键写成 `requirements / arch / management / code`，并点明它们属于**哪根轴**
  （与 `REQ-141` 的 `worker_type` 不同轴）。
- `REQ-178` 把四类 ARCH 禁区（删 ADR / 推翻 ADR / 删层或删层间既有边 / `technology` 增删）**逐条列进 statement**。
- `REQ-180` 统一 handover 负载字段：用已注册事件形状 `from_session / to_session / epoch / mode / reason`
  （ARCH rev33 已登记），并写一句与 `REQ-11`/`AC-45` 的 `from/to/reason` 的对应关系。
- `REQ-179` 写明计数事件、重置条件与"介入后阈值重新起算"。
- `REQ-181` 写明临时写任务如何取得写权（或是明确排除计划外代码写），并验收"已排空但无任务写权仍拒派"。
- `REQ-175`… 等其余按 `fix` 落。

### 4. P2

`reqdiscuss/codist/coverage.json` 不在你的写集内——**别改它**。只在 `report.md` 里记一句：
"`#13` 的理由需督导另行在 coverage.json 改成逐项承接（claims 迁移/模块抽离/基线重冻由 OPS-LOG §36 与 ARCH rev33 承接）"。

## 验收（你跑，贴真实输出）

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m codist.prd check prd/PRD-0001.md
py -X utf8 -c "import json,re;t=open('prd/PRD-0001.md',encoding='utf-8').read();b=json.loads(re.search(r'```codist-prd\n(.*?)\n```',t,re.S).group(1));print('rev',b['revision'],'reqs',len(b['requirements']),'acs',len(b['acceptance']));print('max stmt',max(len(r['statement']) for r in b['requirements']))"
```

期望：`prd check` **exit 0**（warn 允许）；`rev 40 reqs 181 acs 207`；最长 statement ≤300。
另外自查：`AC-198…AC-207` 每条 `criterion` 里的 `cN` 与 `cases` 的 `id` 集合**完全相等**（写个小脚本核，贴结果）。

## 不许

- 不改既有 171 条 REQ / 197 条 AC / `goal` / `out_of_scope` / `undecided` / `schema` / `prd_id` / `title`。
- 不跑 `prd confirm` / `register`（那是督导签名动作）、不 `millestones`/`arch`/`drawing` 任何写命令。
- 不整块重排机器块（diff 要能看出只动了 10 条 REQ 与 10 条 AC + revision + 版本记录）。
- 卡住写 `blocked.md`（含"选了 P0-1 的 (a) 还是 (b)、为什么"）。

## 产物

`dispatch/M9/PRD40/{receipt.md, report.md, gates.log}`（`prompt.md` 只读）。
