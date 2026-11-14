# DRW-0016 / T07 自评审 r1（只读，不跑测试套件）

你是本仓施工轮的**只读评审者**。工作区 `F:\codist`。请按下面的合同逐条审查，给出
P0/P1/P2 计数与逐条 `file:line` 证据。**不要修改任何文件，不要运行测试套件**
（`py -m unittest ...` / `discover` 会挂死）；只读源码、测试、夹具、收据与图纸。

## 被评审对象

| 交付 | 路径 |
|---|---|
| D-01 | `src/codist/review.py` |
| D-02 | `src/codist/review_schema.py` |
| D-03 | `tests/test_m6_review.py`（`ReviewEntry.test_c1`…`test_c4`） |
| D-04 | `tests/fixtures/review/`（只新增 `prd/ arch/ milestones/ drawing/ custom/ readonly/`；`p2-debt/` 不动） |
| D-05 | `dispatch/DRW-0016/T07/receipt.md`（本轮稍后落盘；可先审代码） |
| red 探针 | `tests/review/main/probe.py` |
| 联动 | `src/codist/__main__.py`（`FORWARD`）、`docs/capability-baseline.json`、`tests/test_code_capability_trace.py`、`tests/test_capability_claim_binding.py` |

合同出处在仓库里，可只读核对：
`drawings/DRW-0016.md` 的 T07 机器块（rev4）、`drawings/DRW-0019.md` rev4 §4.1 与
W-03/W-04/W-05、`prd/PRD-0001.md` 的 REQ-127 / AC-152、`docs/M6-REVIEW-REQUIREMENTS.md`
§12.1、`AGENTS.md`。

## 必须逐条回答（每条都要给证据）

1. **四个 case 是否逐条真判**：`tests/test_m6_review.py` 的 `test_c1`…`test_c4` 是否
   分别真的断言了：custom 非零退出且报不支持 / 四个合法 type 都进入检查 / 评审写制品
   （或账本）被拒 / skill 里的命令经 doctor 真实 parser 无漂移？有没有 skipTest、空断言、
   只断退出码不断行为、或用实现内部常量自我循环？
2. **能力表是否只在一处判定、越权写入是否拒**：`review_schema.py` 的 type 闭集与
   `CAPABILITIES` 是否是唯一权威？`review.py` 有没有另写一份角色/事件表？写制品、写账本、
   `request/tick/argue/waive` 的角色限制是否都真的走到这张表？有没有路径能绕过？
3. **run/tick 的形状是否符合 DRW-0019 §4.1 的消费前置**：
   `run --type <闭集> --artifact <仓库相对 POSIX 路径> --root <树根>` 与
   `tick --root <树根>` 是否逐字成立？`--root` 是否是配置/账本/报告的唯一读取基、
   缺省 `"."`？`--artifact` 是否**不**从 `--root` 解析（换 root 不换被评字节）？
4. **惰性导入缺接口时是否 exit 2 并点名**：`run`/`tick` 对
   `review_channel.probe/reuse/backoff` 的缺失、签名不符、返回结构不符，是否 exit 2、
   首行是已登记的 `E_<CODE>: …`、点名缺哪个接口？有没有裸 `ImportError`/Traceback 或
   静默放行？返回结构合同是否写清、可被 T02 实现？
5. **有没有让评审写账本/制品**：`run` 是否只写 `<root>/reviews/` 下的报告文件？
   `check/status` 是否纯只读？`request/tick/argue/waive` 是否只经能力表落账、且
   worker 不直接写账本？有没有用 `--report`、`review_id`、`fid` 等参数把写入引到
   制品/账本/`reviews/` 之外的路径？
6. **能力表只追加没删改**：`docs/capability-baseline.json` 是否只追加了
   `codist.review` 的模块/7 子命令/各旗标（claimed_by=AC-152、owner=supervisor、due=M6）？
   既有条目有没有被改动/重排/删除？`ratchet.total` 与冻结摘要、两个计数断言是否同步？
   新增条目是否都能被真实枚举复算？

## 额外检查（发现即报，不要求穷举）

- `review.py` 的退出码是否稳定：拒绝 2 / 输入或内部 3 / 账本锁 4；首行是否统一
  `E_<CODE>: …` 到 stderr；`--json` 是否排序固定、不读墙钟。
- `request/argue/waive` 的 payload 是否能过 `ledger_shapes` / `ledger_core` 的既有校验
  （不是新造一套）；`waive` 是否要求 operator 授权来源。
- 测试夹具是否只新增、没动 `tests/fixtures/review/p2-debt/`；`custom` 夹具是否故意没有
  合法占位，避免“默认 type”被夹具洗白。
- 有没有碰 `prd/ arch/ drawings/ ledger/ reviews/ skills/`，或对真实仓库根跑
  `codist.closure check`。
- 新模块是否引入 `ledger` / `codist.ledger` 依赖（本仓分层禁令）。

## 输出格式（严格）

先给一行计数：

```
P0=<n> P1=<n> P2=<n>
```

然后逐条：

```
[P0|P1|P2] <一句话结论>
  file:line
  证据：<读到的代码/契约原文>
  影响：<哪条 REQ/AC 或哪个消费者会坏>
  修法：<最小修复>
```

没有发现也要写 `P0=0 P1=0 P2=0` 并列出你核对过的关键行。不要复述收据里的自述，
只信源码与合同原文。
