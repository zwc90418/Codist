# 派工：出第四张图 DRW-0051（M10A：运行期缺陷清偿，REQ-196 ↔ AC-222）

你是本班施工 worker。模型 codex `gpt-6.2-sol`，effort high，工作区 `F:\codist`。

## 本班职责

产出 **DRW-0051 的候选正本与候选 JSON**，让 `codist.drawing check --stage list` 全绿，然后交回执。
**本任务只出图，不写生产代码**：不实现任何修改，不写测试，不改 `src/`、`tests/`、`docs/`。

## 边界（违反即整轮作废）

1. 只许新建/修改：`dispatch/DRW-0051/**`、`run/m11/**`（你写的生成脚本）、`drawings/DRW-0051.rev1.json`。
2. 禁止修改：`src/**`、`tests/**`、`ledger/**`、`arch/**`、`prd/**`、`docs/**`、`drawings/` 下任何**已存在**的文件、`.codist/**`、`reviews/**`、Git 写操作。
3. 禁止写账本：只准跑 `codist.drawing check --stage list`；**不许**跑 `--stage full`、`codist.closure`、登记脚本。
4. 不把机器路径、盘符、凭据写进产物；不造事件类型、不改 AC/REQ 的 id 或 case 名。

## 范围（唯一）

PRD rev51 的 **REQ-196** 与 **AC-222**，一字不多一字不少。
AC-222 四个 case 命令（`{python}` 占位，逐字照抄）：

```
c1 {python} -m unittest tests.test_m10_runtime.RuntimeDefects.test_digest_reproducible
c2 {python} -m unittest tests.test_m10_runtime.RuntimeDefects.test_test_isolation_gate
c3 {python} -m unittest tests.test_m10_runtime.RuntimeDefects.test_close_packet_not_hardcoded
c4 {python} -m unittest tests.test_m10_runtime.RuntimeDefects.test_tls_diagnosed_not_fixed
```

4 个名字逐字出现在某个 step 的 `expect` 里；测试模块 `tests/test_m10_runtime.py`、类 `RuntimeDefects`、4 个方法就是这 4 个名字（由本图用例任务创建）。

## 背景（先读，别猜）

1. `drawings/DRW-0049.md`（rev14）——格式样板：`>` 引言 → 散文 → 一个 ```codist-drawing 围栏 JSON（`codist/drawing@7`）→ 尾部散文。
2. `run/m11/build_drw0049.py` 或 `run/m10/build_drw0048.py`——生成器样板（Python 字典渲染 md + json，改一点跑一次）。
3. `src/codist/drawing.py` —— 校验器即规格，硬门以它为准。
4. `arch/ARCH-0001.md`（rev56）——查模块 id、层、层间边、`existing`/`planned`。
5. **现状事实（我实测过，别重复"发现"）**：
   - `src/codist/supervisor_queue.py:229` 里 `"missing_projection": "REQ-169"` 是**硬编码**，c3 要改成"真实关图命令 + 真实缺口"；
   - `src/codist/doctor.py`（1380 行）目前**没有任何 TLS / certificate 处理**，c4 要新增"只诊断、不修、给绕行路径"；
   - `closure.py`（1476 行）已有 `evidence_digest` / `content_digest`（`closure_model.evidence_digest(entries)`），c1 判据是**同一棵树两次收口摘要逐字相等**；
   - `tests/test_closure_isolation.py`（326 行）已有隔离相关用例，c2 要在其上加"测试不得读 `ledger/` 与 `drawings/` 正本"的门；
   - `REQ-196` 的后半句（"其余 D1–D12 逐条修或记档""0.1.0 无已知 P1"）是**清单型**要求：图里要么给可执行判据，要么在 `must_not` / 交付说明里明确"由收口台账承担，不在本图伪造断言"。**不许**在图里写"已修"。

## 行数硬约束（实测）

- **不许碰**：`ledger_core` 1070（满）、`ledger_shapes` 580（满）、`supervisor.py` 400（满）、`supervisor_loop` 400（满）。
- 未进基线、上限 400：`supervisor_queue` 367、`supervisor_wake` 398（只剩 2 行！）。
- 已在基线、额度 +200：`doctor` 1380、`closure` 1476、`closure_model` 906。
- 新模块 ≤400 行、必须挂**既有层**、声明 component，并走 `planned → existing`。图里写清每个被写文件**预计变化后行数**。`supervisor_wake` 只剩 2 行，优先把逻辑放 `supervisor_queue` 或新模块。

## 已经由督导定死的方向（可以细化，不许推翻）

1. **c1 摘要可复现**：收口摘要**不含**随机路径、绝对路径、时间戳、输出哈希以外的环境噪声；同一棵树连跑两次逐字相等。若现状已满足，图里要给出"为什么满足"的判据（哪个函数、哪个字段被排除），并让用例真的连跑两次比对。
2. **c2 测试隔离门**：加一个**门**（不是纪律）——测试进程读 `ledger/` 或 `drawings/` 正本即失败；门要在 fixture/`setUp` 层生效，覆盖"直接 open 读"与"经 `Ledger` 读"两条路；`tests/test_closure_isolation.py` 已有用例要保持绿。
3. **c3 关图包不硬编码**：`stage=close` 的唤醒包必须给**真实关图命令**与**真实缺口**（来自当时的 closure 检查结果，不许写死 `REQ-169`）。图里钉死：缺口为空时包怎么表示、缺口非空时包怎么表示。
4. **c4 TLS 只诊断**：`doctor` 增加一条检查，能识别"评审通道 TLS/证书失败"并给**绕行路径**（例如换通道/离线评审），**不许**改证书、不许静默忽略错误；诊断结果要落进 doctor 的既有逐项输出与 exit code 口径。

## 任务切分（照这个来）

- **T01 摘要可复现**（c1）
- **T02 测试隔离门**（c2）
- **T03 关图包不硬编码**（c3）：改 `supervisor_queue` 的 close 包构造
- **T04 TLS 诊断**（c4）：`doctor` 新增检查项
- **T05 用例**：新建 `tests/test_m10_runtime.py`（类 `RuntimeDefects`，4 个方法逐字），依赖 T01–T04

每个任务 `intent` 只能是 `red` 或 `green`。

## 硬门清单

1. `authority_of` 每个非空、跨任务唯一、都被某条 wiring 的 `to` 消费；`to` 只能是 `entrypoint:EP-xx` 或本图 authority。
2. 4/4 case 名出现在某步 `expect`。
3. 被写模块预计行数写清且不超额度；新模块 ≤400 行且写层。
4. `created` / `modified`（带 `reason`）/ `writes` 与实际写权一致。
5. `traces.ac_refs` 覆盖 `AC-222`；`scope.req_refs` 覆盖 `REQ-196`。
6. `wiring` 无隐含边；跨任务权威消费写 `resolution_by`（有序）。
7. `prd` 钉 `rev 51` + `7f839cd52383df2d494fbef45d2a08d3a981fe85ae3e88cd2d7dd4ae0d3feca7`；`architecture` 钉 `ARCH-0001` rev56 + `ccdb6250351d35d692faeffae1de8762749ff3ce075d127e412966cf25eaaac2`。
8. schema `codist/drawing@7`、`revision` 1、`drawing_id` `DRW-0051`。
9. 不改层白名单、不加层、不删 ADR。

## 证据命令

```
py -X utf8 -m codist.drawing check --stage list dispatch/DRW-0051/draft/DRAW-0051.md
py -X utf8 -m codist.drawing check --stage list --json dispatch/DRW-0051/draft/DRAW-0051.md   # findings 为 []
```

（`PYTHONPATH=src`；`py -X utf8`，不要裸 `python`。）

## 自评审

```
py -X utf8 scripts/review.py --prompt-file <你的评审提示> --out dispatch/DRW-0051/astra-r1.md --model gpt-6.2-astra --effort high --timeout 1800 --repo F:\codist
```

评审只读 `dispatch/DRW-0051/`、`drawings/DRW-0049.md`、`src/codist/drawing.py`、PRD 的 REQ-196/AC-222，判：范围、5 任务切分、4 case 全覆盖、写集与行数额度、有没有把"清单型要求"伪造成断言。P0/P1 修完再复审；**评审落盘前不许写 `report.md`**。

## 回执

`dispatch/DRW-0051/report.md`：①结论 ②改了哪些文件 ③证据命令与退出码 ④自评审结论 ⑤交给督导的动作清单。

不要写"目标"句式，不要开宿主 Goal，写完回执即回 idle。
