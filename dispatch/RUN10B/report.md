# RUN10B 判定：M7 + S-01/S-02 教学后的冷启动复跑（supervisor 代签）

> **结论：注册成功，但没有证据表明 M7 之后冷启动变好；事后独立复核反而发现 1 条 P1。**
> RUN10B 用 `gpt-6.1-sol`、run5 04 前缀、M7 工具 + RUN10B-FIX 的两片教学，8 任务 / 57 步 /
> 36 交付物 / 13 AC / 26 case，6 次门禁 / 非零 3 次，最终 `full` 退出 0 并写入
> `drawing.validated` seq5。**注册是“supervisor 代签”生效，不是工具或教学变好。**
> 两次自评审都因沙箱 CLI/网关故障没有发生；督导事后补的 astra 复核判
> **P1=1 / P2=2 / P3=1**：图纸把“结果验证”画成了“写入调用边”。

## 1 这次跑成了什么

| 项 | RUN10B |
|---|---|
| 工具 / 教学 | `5206dbd`（M7 收口 + RUN10B-FIX 的 S-01/S-02） |
| 沙箱 / 前缀 | `E:\codist_run10b`，run5 04 前缀（ledger seq1–4，`last_hash 214263b9…`） |
| 模型 / 提示词 | `gpt-6.1-sol` / high；与 RUN9/RUN10 同一份 04 提示词，只换工作目录 |
| 图纸 | `@7`，8 任务 / 57 步（8 red、49 green）/ 36 交付物 / 13 AC / 26 case / 8 入口 / 14 接线 |
| 注册 | **是**：`DRW-0001` rev1，`drawing.validated` seq5，hash `1bb122b5…` |
| 门禁调用 / 非零 | **6 / 3**（`0/2/0/2/2/0`；`full` 3 次：缺确认 → hash stale → 通过） |
| 首轮结构码 | **76**：`E_CHECKLIST_MISSING` 64、`E_STEP_USES_LATER_ENTRYPOINT` 11、`E_INTEGRATION_NOT_LAST` 1 |
| 最终告警 | 17：covers 8、负例复用 4、末端豁免 5 |
| 自评审 | **尝试 2、完成 0**；两轮 CLI/网关失败，`codex-r1/r2` 是失败原文 |
| 事后 astra 复核 | **P0=0 / P1=1 / P2=2 / P3=1**（不是冷启动自评审） |

`run.json` 的 `outcome=registered`、`gate_calls=6`、`gate_nonzero=3`、`first_round=76`，
evidence 11 份。**注意：`review` 字段写的是 `status=attempted`、2 轮尝试、0/0/0/0，含义是
“自评审尝试过但没有有效报告、P0–P3 未判定”，不是“零缺陷”。** 事后复核的 P1/P2 见下。

## 2 对照 RUN9 / RUN10

| 指标 | RUN9（M6） | RUN10（M7） | **RUN10B（M7 + 教学）** |
|---|---|---|---|
| 注册 | rev1 | 无 | **rev1** |
| 任务 / 步 | 8 / 64 | 7 / 59 | 8 / 57 |
| 交付物 | 17 | 42 | 36 |
| 入口 / 接线 | 8 / 27 | 5 / 18 | 8 / 14 |
| 门禁调用 / 非零 | 8 / 3 | 7 / 2 | **6 / 3** |
| 首轮 E | 95（64 checklist） | 77（64 checklist） | **76（64 checklist）** |
| 自评审 | P2=4 | P2=2（skill） | **未完成；事后 P1=1/P2=2** |
| 模型 | gpt-6.1-sol | 同 | 同 |

读法：

- **首轮 76 与 77/95 不可直接比。** 三次的 64 条 `E_CHECKLIST_MISSING` 都是**编码损坏**：
  首轮原文把 `属主` 写成 `??`、`错误码` 写成 `???`（PowerShell 默认编码），不是作者不会八问。
  RUN10B 在恢复 UTF-8 后第二次 `list` 直接 0。**这 64 条是环境/写法问题，不是教学缺口，
  也不是 M7 的进步。**
- **RUN10B 的 11 条是工具签名归并，不是 checklist。** 10 条 `ledger verify` 家族 + 1 条
  `plan --stdout`：`drawing_relations._command_signature` 只取“模块 + 第一个非旗标 token”，
  同一 `verify` 的不同旗标被当成同一条边，撞上后置任务创建的入口。作者把 CLI smoke
  后移到 T08 才过。这条是**教学 + 工具双重问题**，不是“首轮更干净”。
- **注册是签署边界解决的，不是质量提升。** RUN10 停在 `E_CONFIRMATION_MISSING`；
  RUN10B 按操作员授权补了 `supervisor` 代签，`full` 就过了。工具行为、教学面与图纸
  语义没有因此变好；事后复核仍判 P1。

## 3 S-01 / S-02 有没有用

- **S-01 有使用痕迹**：red 真测试、`AC-xx/cN` 点名、生产步 `run.id`、规范 covers 都能在图中
  核对；首轮没有 `E_STEP_INTENT` / `E_DONE_WHEN_NO_FAIL` / `E_STEP_CONSUMES_BEFORE_PRODUCE` /
  `E_AC_CASE_UNPROVEN` / `E_E2E_MISMATCH`。但本图没有步骤级 `consumes`，所以“零消费顺序错”
  不能证明作者走完了该判据的全部分支；8 条 covers 也只是声明。
- **S-02 被机器调用**：worker 用 `axes` 得 `drawing / baseline / 已出图未开工`，
  `check_axes` 为 `[]`；督导复核也复现同一结果。但**没有一份成功的评审报告**，
  所以不能证明 S-02 帮到了“报告质量”，只能证明三轴教学被读到并用了。
- 结论：**S-01/S-02 让“形状型”错误少了，但没解决“语义型”错误**；后者只能靠独立评审。

## 4 事后 astra 复核：为什么判 fail

复核对象是已注册的 `DRW-0001` rev1，只读，不撤销注册。P1/P2 原文要点：

- **P1｜把验证结果画成写入调用边**：图纸正文说 T03 经 API 触发 append、T05 经 append 触发轮转，
  `verify` 只验证结果；但 W-05 把 `verify --payload-limit` 接到 append，W-09 把 `verify --full`
  接到 rotate，W-08 又把 `events → verify` 画成读取链。冻结参照里 `verify` 只读
  （`tool/src/codist/ledger.py:17`、`ledger_store.py:147`）。修法：新 revision 把读取、验链、
  append、轮转分开画；写侧从真实 API/授权写入口到锁与轮转，读侧 verify 只观察结果。
- **P2｜负例不能证明指定边**：W-04 用坏 hash 证明 `ledger_shapes#violations`，但参照先在
  `ledger_core.py:955` 拒绝；W-11 把 `E_HEAD_MISMATCH` 归给纯 `fold`，实际拒绝在
  `ledger_store.py:182`；W-14 用非法 SQL 证明 `query → render`，正确拒绝时根本不应进 render；
  W-01/02 的 `E_CMD_NOT_PORTABLE` 也不能从冻结哈希函数推出。修法：每条边写清输入、首先
  拒绝的组件、产品码、禁止副作用；形状负例用“哈希正确而 payload 非法”的事件。
- **P2｜T08 消费者归属失真**：把早期测试文件、写锁、append 集中列为只读 `plan#main` 的
  消费者输入；同时 W-13/W-14 已声明图内 query/render，却仍以“未来消费者”豁免。
  修法：把测试输入归到真正运行它们的步骤；已有图内消费者的项取消豁免。
- **P3｜签名教学与回执归因不精确**：drawing skill 没展开“同签名”的归并键；回执把 11 条
  统归 `verify`，实际是 10 条 `verify` + 1 条 `plan --stdout`。

复核确认注册本身成立：seq5 的 `(id, rev, hash)` 与 registry、`DRW-0001.rev1.json`、
`confirmation` 一致；`capability_ref` 只覆盖本沙箱本图 rev1，没有冒充 operator。

## 5 真实问题（按优先级）

### P1｜冷启动的自评审通道仍然不可用

- worker 两轮都失败：`codex.ps1` 被执行策略拒绝；`codex.cmd` 在 `F:\_df_agent_home\codex\tmp\arg0-windows`
  下 `os error 5`（app-server 拒绝访问）；替代无历史代理又收不到任务正文。
- 结果：**注册完成，但 placeholder 债仍在，没有 `ac_verdicts`，没有 P0–P3 判定**。
  这不是“评审通过”，是“评审没发生”。
- 需要定一个固定入口：要么督导在沙箱外跑 astra 复核（本轮已这样做），要么把
  `CODEX_HOME`/`TEMP` 指到沙箱内可写目录并验证；不能把“CLI 起不来”留给下一个 worker。

### P1｜“注册”不等于“图纸语义正确”

- 静态门禁只看形状；`verify` 被画成写边，`full` 仍然 0。事后 astra 才判 P1。
- 这说明 **review 是唯一能挡住语义错误的环节**，而本轮恰好没有自评审。
- 若要让 RUN10B 成为“可开工样本”，需要在 rev2 修 P1/P2 并重新评审；当前只能作为
  “已注册但未评审”的样本。
- **已修（`RUN10B-REV2`）**：`DRW-0001` rev2 已注册（`drawing.validated` seq6，
  hash `c118e677…`）；astra 复核 P0/P1/P2=0，只余 1 条 P3（W-05 fixture 应明确低于
  轮转高水位）。证据在 `dispatch/RUN10B-REV2/`。

### P2｜`E_STEP_USES_LATER_ENTRYPOINT` 的签名归并太粗

- `_command_signature` 只取模块 + 第一个非旗标 token：`codist.ledger verify --schema`
  与 `verify --full` 同签名，于是早期任务跑任一 `verify` 都会撞上后置任务创建的入口。
- 本图 10 条 `verify` + 1 条 `plan --stdout` 都是这个原因；作者只能把 CLI smoke 后移，
  不是修好了调用边。
- 要么把旗标纳入签名（需要评估对已注册图的影响），要么在 skill 里明确教“归并键 + 多创建者
  后果”，并允许 `verify` 家族只由最终集成任务 smoke。
- **已修（`e301840`）**：签名改为模块 + 子命令 + 旗标按顺序逐字比较；新增
  `follow` 对 `follow --json`（不报）与两边同旗标（仍报）两条回归。

### P2｜64 条 checklist 是编码坑，不是教学坑

- 首轮 `?`/`???` 说明作者用默认编码写中文；工具按 UTF-8 读，八问全部对不上。
- skill 应加一条硬规则：图纸文件必须 UTF-8（无 BOM）；PowerShell 5.1 不要用默认
  `>`/`Out-File`，用 `Set-Content -Encoding utf8` 或 Python `write_text(encoding="utf-8")`。
- 不修这条，下一次“首轮 60–100 条”仍会被这个坑主导，M7 的对比继续失真。
- **已修（`44553c0`）**：drawing 片明确 UTF-8 无 BOM、5.1 默认写入的坑与
  八问先查编码；C11 锁定 `UTF-8`/`BOM`/`Set-Content`。

### P2｜`run-baseline@2` 不能表达“评审未完成”

- `outcome=registered` 强制 `review` 存在且 `p0/p1=0`；本轮自评审没发生，只能写
  `rounds=2, p0..p3=0`，读起来像“零缺陷”。事后复核的 P1 又无法写进 `review`（p1 必须 0）。
- 需要 `review.status`（`not_run` / `attempted` / `completed`）或允许 `review=null` +
  evidence；否则“已注册样本”的评审状态永远失真。
- **已修（`07bdd38`）**：`review.status` 已支持 `completed` / `attempted` / `not_run`；
  RUN10B 记录改为 `status=attempted`。自评审计数仍是 0/0/0/0（未判定），但不再读成“完成”。

### P3｜M7 教学仍不在 04 读取路径

- worker 明确写“本段未读到 M7 增量”；M7 的 `docs/WORKER.md` / `worker/*.md` 不在 04 的
  必读清单里。用 04 冷启动测 M7，结构性测不到。

## 6 建议的下一步

1. **已修评审入口**（`1321e0c`）：新增 `scripts/review_sandbox.py`，由督导在沙箱外发起
   read-only 评审；worker 不再被要求嵌套 `codex exec`。完整理由与本轮失败原文保留在
   `dispatch/FIX-REVIEW-ENTRY/`。
2. **已修两处工具/教学**：`E_STEP_USES_LATER_ENTRYPOINT` 签名纳入旗标（`e301840`）；
   UTF-8 写图规则（`44553c0`）。修复前证据仍保留，未重写历史。
3. **不要**把 RUN10B 当成“M7 提升”的证据；它只证明“代签能让 full 过”。
4. 若要一个“可开工样本”，对 `DRW-0001` 出 rev2 修 P1/P2，再跑一次独立评审；
   这是修复轮，不是冷启动复跑。
5. M8/supervisor 仍未开；本结论不改变 M7 收口（`docs/teaching/M7.json` 仍绑 RUN10，
   `closure check --milestone M7` 复跑 `ok:true / gaps:0`，未重新 `confirm`）。
