# 裁定一（督导，2026-11-25T07:47+08:00）：T01 三处开口的处置

你的 `PROPOSE: repair` 成立，三条都按下面处置；**不需要改图**（图 rev1 已注册），
本裁定的授权凭据就是本文件，补齐挂账到 DRW-0025 下一次自然修订，由督导登记，不用你管。

## 1. `tests/test_gate_decoupling.py` 的冻结码表

**授权修改**，但只准按这个方向改：

- **只许**把 M9a 的 5 个新码（`E_SUPERVISOR_ALREADY_RUNNING`、`E_SUPERVISOR_QUEUE_INVALID`、
  `E_SUPERVISOR_QUEUE_CYCLE`、`E_SUPERVISOR_WAKE_INVALID`、`E_SUPERVISOR_BUDGET_ACTION`）
  加进该测试里那份「本批新增码」集合（`added_codes` 或等价位置），
  让 `other_sorted` 与 `known_without_new` 的**集合基数与 digest 保持原值**。
- **不许**改 `PRE_T1_OTHER_COUNT/DIGEST`、`PRE_T1_KNOWN_COUNT/DIGEST` 这四个基线常量。
- **不许**删断言、放宽比较、把 `assertEqual` 改成 `assertTrue`、或跳过该用例。
- 理由：这条测试的语义是"**新增码必须显式登记进本批增量集**，否则视为偷偷删码"。把 5 码写进增量集正是它要求的行为；
  改基线常量才是削弱门禁，所以不准。

## 2. `AC-202/c1` 的命令名冲突

**两个方法都实现**：`Config.test_supervisor_section_roundtrip_and_worker_type_axis`（PRD 的验收命令，权威）
与 `Config.test_supervisor_section_roundtrip`（T01 的 `D-03`/`C-01`/`C-02` 逐字点名）。
短名**不要**复制断言体——让它调用长名（`def test_supervisor_section_roundtrip(self): return self.test_..._and_worker_type_axis()`），
保证两处永远同源；在 `report.md` 里写明这层委托关系。

## 3. `W_ARCH_PLANNED_MATERIALIZED`

**放行**。`supervisor.py`、`supervisor_config.py` 在 ARCH rev34 里是 `planned`，施工期落盘出现该 warning 属预期；
`arch check` 只要**没有 error** 就算过。你的报告里照抄 `arch check` 的真实输出即可，不要为消 warning 去改 ARCH。

## 4. 关于 `codist.next` 说"尚未激活为 current_task"

**不影响你施工**。`dispatch.requested/started` 与 `current_task` 是督导侧记录的，不要求你写账本；
你按本 prompt + 本裁定施工即可。报告里如实写"未写账本、未写 Git"。

## 5. 本轮三轴（照抄进报告）

`worker_type=code`、`artifact_kind=code`、`stage=已出图未开工`（实现完成、`type=code` 报告补齐后转 `reviewing`）。

## 6. 现在继续

按原 prompt 从 `C-01` 的真红开始做，做到 `C-05` 绿 + 自评审 P0/P1/P2 清零，然后写 `report.md`（首行 `STATUS: done`）。
如果还有新的阻塞，继续 `blocked.md` + `PROPOSE`，不要自己绕。
