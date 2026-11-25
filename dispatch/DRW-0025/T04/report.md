STATUS: done

自评审：由督导侧独立发起（scripts/review.py，gpt-6.2-astra，read-only）

## 验收结论

- 错误码：`E_DEPENDS_CYCLE` 仅从 `OTHER_CODES` 存量比对扣除，不计入全仓并集新增。T01 五码、`PRE_T1_*` 与摘要断言均保持不变；`EDIT_CANDIDATE` 已包含该码，未改夹具。见 `tests/test_gate_decoupling.py:127`、`tests/test_gate_decoupling.py:879`。
- 阶段委派：从已注册 PRD 和准备好的制品出发，匹配授权后实走 ARCH 代签注册、里程碑确认与已注册首图激活，最终进入 `dispatch`；缺项或 revision 不匹配时停在原阶段并返回 `BLOCK_CONFIRM_REQUIRED`，无新增事件。ARCH 工作稿不改写。见 `src/codist/supervisor.py:157`、`tests/test_supervisor_queue.py:199`、`run/05-c05-delegation.out`。
- 队列耗尽：未覆盖全部 REQ 时只停机待命，不进 `close`、不产唤醒包；覆盖后进入 `stage=close`，原子发布内含 L4 的 `run/supervisor/wake_packet.json`，同一证据重放字节一致，不写账本。见 `src/codist/supervisor.py:213`、`src/codist/supervisor.py:357`、`tests/test_supervisor_queue.py:257`、`run/06-c06-exhausted.out`。
- 边界：T04 生成 `close` 唤醒包；常驻 `wait` 和 Push 消费仍归 T05。本轮验证的是收口交接，不是替操作员关闭里程碑。

## 原始证据

- 三条指定验收均 `exit=0`：`run/00-accept-codes.out`（25 项）、`run/07-targeted.out`（22 项）、`run/08-arch-check.out`（0 错误；`W_ARCH_PLANNED_MATERIALIZED` 与既有 `W_ARCH_BUDGET_UNCALIBRATED`）。R1 错误码组合门禁 `run/00-codes.out` 亦 `exit=0`（34 项）。
- C-01 原始红灯保留在 `run/01-c01-red.out`；C-02 到 C-06 的逐条输出在 `run/02-c02-green.out` 至 `run/06-c06-exhausted.out`，本轮输出哈希在 `run/gates.log` 的最新同名记录中可复算。
- 两项配置写入失败与本任务无关，原因是默认 `TEMP`/`TMP` 指向宿主临时目录，沙箱拒绝配置原子写入所需的目录操作（`PermissionError` / WinError 5）。同一测试改用工作区临时目录后为 `exit=0`，未修改配置代码或测试。原始双失败、系统异常及对照见 `run/01-config-write-perm.out`。
- 本沙箱的 `py` 启动器未发现已安装解释器，验收使用同一台机器上可直接调用的 Python 3.12.9，保留 `-X utf8` 与指定参数，并将 `TEMP`/`TMP` 指向工作区。未写仓库账本、未写 Git、未运行全量套件或自评审。

## 评审 R1 处置

- **P1-1 已修**：入队前把索引的图号、版本、哈希与已验证账本的 `drawing.validated` 对照。孤儿索引、版本不符、哈希不符均报 `E_DEPENDS_CYCLE`，原队列字节不变。证据：`run/10-p1-1-registration.out`。
- **P1-2 已修**：首次施工前按账本阶段做确认；有 pending 但无对应委派时停 `BLOCK_CONFIRM_REQUIRED`，add 后 drop 至空时显式待命。有匹配委派才激活并移出队首。证据：`run/11-p1-2-stage-gate.out`。
- **P1-3 已修**：阶段代签只消耗当前对象、版本和有效期均匹配，且 `authorization` 用途为 `design confirmation` 的委派。同对象同版本的规模额度授权不能代签。证据：`run/12-p1-3-grant-purpose.out`。
- **P1-4 已修**：有效委派使未注册候选图经评审门和 `drawing.check_file` 正式注册，再激活进入 `dispatch`。夹具不预写注册事实，核对校验器事件、索引与代签归档，工作稿字节不变。证据：`run/13-p1-4-candidate-registration.out`。
- **P2-1 未修**：REQ-169 尚未提供 L4 生成入口，`ledger view` 当前只接受 L1/L2。移除伪 L4；覆盖齐全仍发收口唤醒，但包仅声明 `missing_projection: REQ-169`，不声称交付 L4。本条取代上文「内含 L4」的旧结论。证据：`run/14-p2-1-l4-gap.out`；依赖见 `known-risks.md`。
- **P2-2 已修**：repair 弹回后，在任何主图完成事件前，从正式任务投影断言当前任务是主图 `T01`，再让假 worker 继续该任务。证据：`run/15-p2-2-repair-resume.out`。
- **P3 已修**：保留注入时刻，队列文件序列化统一转 `Asia/Shanghai`；同时断言 `updated_at` 和 `enqueued_at`。证据：`run/16-p3-timezone.out`。

`run/17-targeted.out`：34 项通过；`run/18-arch-check.out`：0 错误，保留 planned 落盘与预算未校准两条告警。未新增错误码，未修改 `PRE_T1_*`、摘要/哈希类既有断言、仓库账本或 Git；未发起自评审，待督导独立复审。

## 评审 R2 处置

- **CP-1 已修**：按最后一个冒号提取授权用途。带时刻的 `design confirmation` 委派推进至 `milestones`，完整授权来源写入架构注册事件（`run/19-cp1-timestamped-grant.out`）；同对象同版本的 `ratchet` 委派仍停在 `BLOCK_CONFIRM_REQUIRED`（`run/20-cp1-ratchet-rejected.out`）。
- **L4 缺口已登记**：`known-risks.md` 的 `R2-L4` 明确了 AC-199/c5、REQ-173、解除条件与 M9 收口责任；不生成伪 L4，无 `l4` 的断言和 c5 判据均未改动。
- **定向验证**：`run/21-targeted.out` 共 20 项通过，退出码 0。因 `py` 启动器未找到解释器（退出码 112），直接用 Python 3.12.9 执行相同参数。未发起自评审，待督导独立复审。
