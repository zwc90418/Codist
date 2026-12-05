**作者侧图纸与回执：`fail`，P0=0、P1=1、P2=1、P3=0。整轮注册：`blocked`；计入外部账本后，P0=1、P1=1、P2=1、P3=0。** r2 的查询入口 P1 和报告 P2 已闭环；返回层 P1 还差 `W-25`。现存 P2 是图纸总述与具体测试契约不一致，不是对报告重复计数。

| r2 复审项 | 结论 | 核验结果 |
|---|---|---|
| P1-1：负例返回层 | **部分闭环** | 内存探针确认：`W-22` 的 `violations` 返回违例列表，`payload_report` 抛 `EnvelopeError(E_LEDGER_SCHEMA)`；`W-12` 的超限负载由 `envelope_report` 抛 `E_PAYLOAD_TOO_LARGE`。`W-13` 已将非签名第二时钟的 `E_LEDGER_SCHEMA` 明列为 M1 对 `payload_report` 的扩展，职责见 `drawings/DRW-0001.md:947`。`W-18`、`W-19` 均指定从 `Ledger.append` 测试 `CasConflict`、`PermissionError` 到产品码的映射，不由测试翻译。`W-25` 的缺口见下。 |
| P1-2：`EP-06` 公开查询入口 | **图纸合同闭环** | `EP-06.invoke` 公开 `--format table\|json` 和 `--sql SELECT_SQL`；T07 的 `D-01`、`D-02`、`C-07-04` 连起 `ledger#main → ledger#query_fold`。`W-14` 与 `C-08-01`–`03` 绑定同一组 CLI 测试：正例从公开入口查询；反例从该入口提交 `UPDATE`、`ALTER`、多语句和持久库写入，断言产品退出 `2`、stderr 首行 `E_CAPABILITY`、文件和事件均不变。见 `drawings/DRW-0001.md:302`、`drawings/DRW-0001.md:520`、`drawings/DRW-0001.md:2219`、`drawings/DRW-0001.md:2230`。这是测试声明，不是运行结果。 |
| P2-1：worker 报告 | **报告闭环** | `F:\codist\dispatch\RUN12\worker-report.md:33` 区分了 4 条直接 CLI 拒绝命令（含无夹具的 `W-06`）与 21 条独立负例测试声明，复算相符。报告也明确 `W-17`、`W-19`、`W-25` 不得写入**目标事件**，但可保留**拒绝证据**。 |

**仍须修正**
- **P1 — `W-25` 仍可能返回正确的码，却没经过所声明的接线。** `drawings/DRW-0001.md:685` 写的是用未登记事件触发 `allowed_roles` 空集；但冻结实现 `tool/src/codist/ledger_store.py:314` 会先记录拒绝并抛 `CapabilityError`，走不到 `tool/src/codist/ledger_store.py:320` 的 `allowed_roles`。单独调用未知码 `spec` 得到 `KeyError` 也不能证明这条边。`drawings/DRW-0001.md:1501` 的 T05 `D-01` 只明示了前两种映射，`allowed_roles` 仅列在 `consumes`。应补明空集到 `E_CAPABILITY` 的生产调用路径，并要求 `W-25` 在绕过该路径、只由前置分支返回同码时判失败。
- **P2 — 图纸总述仍把所有独立负例概括为“零副作用”。** `drawings/DRW-0001.md:28` 与 `W-19`、`W-25` 要求留存拒绝证据的具体条款冲突。应按已修正的 worker 报告区分两类断言，不要把“未写目标事件”写成“未写任何事件”。

**哈希与现态。** 用冻结工具的 `drawing_hash` 和独立规范化 JSON 后的 SHA-256 两种方法，均得到 `13ed6887a13cbed18ff95264eab739ec7aba3ee6fdc34d57a1d5ff80ff2bf199`；与 `placeholder.json`、`dry-run.md`、`worker-report.md`、`receipt.md` 的现稿引用全部一致。纯检查复跑为 **0 block、3 条 `W_E2E_COVERS_DECLARED`**（`EP-04`、`EP-05`、`EP-06`）；不可达 AC、关系检查、占位校验均为 `[]`。13 个 AC 的 26 个 case 均匹配原命令及预期退出码，**未执行产品验收**。

阶段：M1 图纸 r3 只读复审完成。账本仍为 3,621 字节、4 行；首行有 BOM，第 2、3 行分别在第 631、628 列解析失败，第 4 行 `seq=4`，与 HEAD 的 `last_seq=5` 不符。图纸未签、未注册，worker 仍为 `STATUS: blocked`。  
最后命令与退出码：本次 `python.exe -I -B -X utf8 -` 只读复核退出 `0`；未重跑会写日志的正式入口。回执记载的最后正式命令 `ledger verify --full` 退出 `2`。  
下一步：作者补正 `W-25` 和图纸总述后更新哈希引用；督导从可信基线成套恢复账本与 HEAD，补独立试跑，再走正式门禁。