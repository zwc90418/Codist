# M9-PRD41：按 astra r2 再修一轮（rev40 → rev41，编号不变）

你是本仓施工 worker。**只改 `prd/PRD-0001.md`**。不 Git、不跑全量套件、不碰 `src/ tests/ arch/ drawings/ reviews/ reqdiscuss/ docs/`。

## 必读

1. `dispatch/M9/REVIEW-PRD39/astra-r2-rev40.md`（本轮 6 条 + `previous_findings` 里 4 条 not-fixed/partial）
2. `src/codist/ledger_shapes.py`（`dispatch.ended` 的 `outcome` 闭集 `DISPATCH_OUTCOMES`）、
   `src/codist/flow_model.py`（`review.requested` 是 `completed → reviewing` 的转换依据）、
   `src/codist/ledger_view.py`（attempts/退避 fold 读哪些事件）。
3. rev40 快照：`prd/PRD-0001.rev40.json`（若不存在就用 `prd/PRD-0001.md` 当前版做基线对比）。

## 六处改法（照做，不许换方案）

### 1. P0｜REQ-172 的中断结清走**新事件**，不碰 `dispatch.ended`

把 REQ-172 里"补 `dispatch.ended{outcome:"supervisor_interrupted"}`"整段换成：

> 无信封且子进程已确认消亡时，补记 **`dispatch.reconciled{dispatch_id, reason:"supervisor_interrupted"}`**
> （新事件，**不写入 `dispatch.ended`**、不改 `DISPATCH_OUTCOMES` 闭集）；fold 依据该事件关闭在途派生，
> **不产生 `attempts` 与连续失败/退避计数**。`REQ-08` 正文与其 `dispatch.ended` 语义**均不变**。

并在 statement 里补一句"该事件属加性契约，登记在 M9 施工轮的账本事件闭集里（不命中 ARCH 四类禁区）"。
`AC-198` 相应增加 case：①中断派发**不产生** `dispatch.ended`；②`attempts` 与退避档位与中断前一致；
③历史事件回放（`ledger verify --full` + L1/L2 重建）不受影响。

### 2. P0｜`AC-200` c1 的"零次"口径

criterion 改为：「c1 一个 tick 内识别 `.done.json` 并推进**首个合法动作**，验收与派工分 tick 依序；
全程 **0 次 Agent 督导调用**、**0 次新增评审通道调用**（通道探针/`review.started` 计数不增），
但保留首次进入 `reviewing` 所需的 `review.requested` 事件；复用的是轮内**同一份** `@2` 报告（哈希相同）」。

### 3. P1｜`AC-206` c3 让**旧消费者读同一条新交接事件**

criterion 改为：「c3 同一条 `supervisor.handover` 分别走新旧读取接口：旧视图的 `from/to/reason`
逐项等于写入的 `from_session/to_session/reason`；同时断言循环未中断（无 `loop.stopped/started`）且旧 `epoch`
会话的后续命令被拒」。

### 4. P1｜`AC-204` c2 的 L4 投影要分 stage

criterion 改为：「c2 分两具夹具：①普通阶段重建 L1–L3 且**不加载 L4**；②`stage=close` + 受管债务表夹具，
删缓存后由同一事件流与债务快照重建，逐层比对（L4 含受管债务条目与 `seq`）」。

### 5. P1｜`AC-200` c2 补风险 note

criterion 的 c2 列表加一项：「在途任务收到 `affects_current=true` 的风险 `note` 也生成 `wake_packet` 并让 `wait`
立即返回；无关 note 作为对照不触发」。

### 6. P1｜`REQ-179` 计数单位与去重键

statement 补一句：「计数单位是**未收敛轮**：同一修轮内既有 P0/P1 的 `review.received` 又以 `max_rounds_reached`
收尾，**只计 1 次**；下一独立失败轮才 +1；介入（`repair`/改图/换组）后从 0 重新起算」。
`AC-205` 加该序列的 case（同轮双证据只计 1 次 → 下一轮才达 `K` → 熔断）。

## 升版

`"revision": 40 → 41`，版本记录区最前加：
`> 版本记录：**rev41**（2026-11-25）按 astra r2（P0=2/P1=4/P2=1，dispatch/M9/REVIEW-PRD39/astra-r2-rev40.md）再修：REQ-172 中断结清改为新事件 dispatch.reconciled（不碰 dispatch.ended）、AC-200 零次口径与风险 note、AC-206 旧消费者读同一事件、AC-204 分 stage 验 L4、REQ-179 计数去重；编号与 M1–M8 条款不变。`

## 验收（你跑，贴真实输出）

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m codist.prd check prd/PRD-0001.md     # M9 新条款 0 block（confirmation/baseline 两道督导门未过属预期）
py -X utf8 -c "import json,re;t=open('prd/PRD-0001.md',encoding='utf-8').read();b=json.loads(re.search(r'```codist-prd\n(.*?)\n```',t,re.S).group(1));print('rev',b['revision'],'reqs',len(b['requirements']),'acs',len(b['acceptance']),'max',max(len(r['statement']) for r in b['requirements']))"
```

期望：`rev 41 reqs 181 acs 207 max ≤300`；`prd check` 里**除 `E_CONFIRMATION_STALE` 与 `E_PRD_BASELINE_PIN` 外无 block**。
另写个小脚本核 `AC-198…207` 的 `criterion` 里的 `cN` 与 `cases` 的 `id` 集合相等，贴结果。

## 不许

改既有 171 条 REQ / 197 条 AC / 其它顶层字段；跑 `confirm`/`register`/`milestones`/`arch`/`drawing` 写命令；
整块重排机器块。卡住写 `blocked.md`。

产物：`dispatch/M9/PRD41/{receipt.md, report.md, gates.log}`。
