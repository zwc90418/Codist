# DRW-0016 / T06 结果（N1：通道④在 `milestone_confirm` 可达）

## 1 结论

`milestones confirm` 现在把**被确认 plan 里声明的里程碑 id** 传给影响面判定，
`arch/grants/*.json` 里 `scope.milestones` 命中的授权真的能用：确认通过，并把
`gate=grant` / `grant_id` / 授权来源（`capability_ref`）/ 到期 / 命中里程碑写进确认输出
（stdout 一行 + `--json` 的 `gate` 对象），且**同时标注当时的 `impact` 等级**——授权放行
不等于「影响面为 none」。过期、形状坏、范围不覆盖仍然 fail-closed 拒，并单列
`E_IMPACT_GRANT_MISS`（「授权未命中（不是「没有授权」）」），与「没有授权」区分。
到期判定只用注入的 `--now`，不读墙钟。

## 2 改了什么

| 文件 | 改动 |
|---|---|
| `src/codist/arch_impact.py` | `grant_allows(milestones=)` 按里程碑集合取交集；新增 `_milestone_context` / `_grant_miss_reason` / `_grant_miss_findings`；新增 `point_verdict`（hold + gate 一次判定），`check_hold(milestones=)` 变成它的 `["hold"]`；`_point_hold` 接受里程碑集合 |
| `src/codist/milestones.py` | 新增 `_plan_milestone_ids` / `arch_gate_report` / `gate_line`；`arch_gate` 变成兼容包装（旧返回值不变）；`main` 从被确认 plan 取里程碑上下文、成功时打印/输出 gate 留痕 |
| `tests/test_audit_impact_channel.py` | 新建，8 条：无授权挡 / 有效授权放行并留痕 / `--json` gate 事实 / 过期拒 / 里程碑不匹配拒 / 同一授权命中才放行 / 坏形状拒 / 无时区 `--now` 拒且不崩 |
| `tests/test_arch_impact_channel.py` | 新建，9 行别名：让 `discover -p "test_arch_impact*.py"` 覆盖同一批用例（图纸 W-15 的 `tests.test_audit_impact_channel` 也照旧能找到） |
| `tests/fixtures/audit/grant-channel|grant-expired|grant-bad-shape/` | 新建：有效 / 过期 / 缺字段三份授权夹具（测试只复制进临时根） |
| `dispatch/DRW-0016/T06/probe_channel.py` + `.out.txt` | 收据探针与输出（§3 的通道表与 confirm/close 对照来自它） |

## 3 退出条件实跑（`$env:PYTHONPATH='F:\codist\src'`，仓库根）

| 命令 | 输出 | 退出码 |
|---|---|---|
| `py -3 -m unittest discover -s tests -p "test_arch_impact*.py" -t .` | `Ran 53 tests` / `OK` | 0 |
| `py -3 -m unittest discover -s tests -p "test_milestone*.py" -t .` | `Ran 104 tests` / `OK`（最终复跑，T05 落地后） | 0 |
| `py -3 -m codist.impact check --root . --now 2026-11-08T21:00:00+08:00` | `记录可用：arch/impacts/PRD-0001.rev28__ARCH-0001.rev14.json（等级 minor）` | 0 |
| `py -3 -m codist.milestones check --root .` | （无输出，无 findings） | 0 |

补充：`discover -p "test_impact*.py"` → `Ran 38 tests` / OK / 0；
`py -3 -m unittest tests.test_audit_impact_channel`（W-15 e2e）→ `Ran 8 tests` / OK / 0。
另有独立回归 `tests/test_audit_impact_grant_gate.py`（9 条，判据与本目录既有断言不共享）
同样全绿；`dispatch/DRW-0016/T06/run_exit_commands.py` 的 CMD1–CMD6 全部 `_EXIT=0`
（收据见同目录 `exit_commands.txt`；CMD6 = `test_audit_impact_channel` + 新文件的 17 条）。

## 4 回归证据

- 用户点名的三个相关面在**最终工作树**上全绿：53 / 104 / 38（`exit_commands.txt`）。
- 全量 `discover` 最终一次：`Ran 2425 tests`，`FAILED (failures=22, errors=1)`，原始输出见
  `full-suite.txt`。这 23 条都不是 T06：失败集中在真实仓状态 / 能力基线 / 提交范围
  （`test_capability_claim_binding`、`test_contract_e2e`、`test_install_clean_env`、
  `test_m5_gates`、`test_scope_reverse`、`test_review_debt`、`test_next_stage` 等）与 T03/T05
  在途改动；唯一 error 是 `test_layers` 读到别人新写的 `tests/test_code_capability_trace.py`
  带 BOM。**没有任何失败 traceback 指向 `arch_impact.py`、`milestones.py` 或
  `tests/test_audit_impact_*`。**
- 时间线（并行施工，必须如实说明）：19:48 第一次退出命令 4/4 为 0；19:52–19:57 T05 在改
  `milestones.py`（新增上游 pin 核对），中间态曾让 `test_milestones` 变红
  （`E_MS_PRD_MISMATCH … 账本里没有 PRD-0001 的任何 prd.registered`），不是 T06 的文件；
  T05 落盘后 20:01 复跑，6 条命令再次全 0。T06 只改 `arch_impact.py`，未碰 `milestones.py`
  与其它 worker 的文件。

## 5 偏差 / 需要督导知道

1. **EP-07 缺 `--now`**：`codist.impact status --root tests/fixtures/audit/grant-channel` 无时钟，
   无法判过期（fail-closed），且夹具只有授权文件没有账本 → 退 2，与图纸 e2e 期望 0 不符。
   建议注册时给 EP-07 补 `--now` 并给夹具补可判定账本。
2. **X-01 措辞**：X-01 说「同一状态下 `milestone_close` 仍报 hold」，但既有
   `test_milestone_hold.ChannelFourTest.test_grant_opens_only_the_authorized_milestone` 锁的是
   「授权 M1 → close M1 放行、close M9 挡」。T06 沿用既有语义（不改那条测试）；范围不覆盖时
   close 仍挡。需要决定是改 X-01 措辞，还是另起需求把通道④收窄为只放行 confirm。
3. **提交归属**：`18b635e`（消息 T02+T04）把 T06 的文件一并提交了，本轮未执行
   `git add` / `git commit`。当前工作树里 `src/codist/arch_impact.py` 还有两处**外部未提交**
   加固（`--now` 的时区校验、坏授权文件不静默跳过，见 `load_grants_with_problems`）；
   我保留并复跑了全部相关测试（上表数字即加固后的结果）。
4. **多出一个未在 `created` 里声明的测试文件**：图纸 T06 的 `created` 只列了
   `tests/test_audit_impact_channel.py`（W-15/C-01 按这个名字找），而用户要求的
   `discover -p "test_arch_impact*.py"` 只能按文件名匹配，所以加了 9 行别名
   `tests/test_arch_impact_channel.py` 让同一批用例被这条口径跑到。若声明检查要求
   「新建文件必须在 `created` 里」，请督导把该路径补进 T06 的 `created`（或指示我改成
   单文件 + 调整退出条件的口径）。
5. 同目录 `_probe.py` / `_probe2.py` / `test_audit_impact_grant_gate.py` /
   `run_exit_commands.py` / `exit_commands.txt` 是并行复核的产出（第二组独立回归与收据），
   见 §6；它们没有改本 worker 的文件。
6. `proposal.md` 已写：仍请求督导对上面 1/2/4 三处给决定，但退出条件已 4/4 exit 0，
   不构成阻塞（不需要因此停下）。

## 6 第二组独立回归与两处加固（并行复核，已并入本目录）

- `tests/test_audit_impact_grant_gate.py`（新建，9 条全绿）：① 有效授权命中 → confirm 退 0，
  stdout 有 `gate=grant` / `grant_id` / 授权来源 / 到期 / `影响面等级 major`，`--json` 的 gate
  同源；② 过期 → 拒并点名到期，**只**把 `expires_at` 改到未来即通过；③ 里程碑不匹配 → 拒，
  **只**把 scope 改到 M6 即通过；④ 无时钟 / 无时区 / 不可解析的 `--now` 都 fail-closed 且
  **不抛异常**；⑤ 坏 schema / 读不动的授权文件报「坏授权」，不静默当成「没有授权」。
- `src/codist/arch_impact.py` 两处加固：`active_grants` 先 `is_iso_at` 校验注入时钟再比较
  （naive / 不可解析以前会抛 `TypeError`/`ValueError`，现在报 `E_IMPACT_GRANT_SHAPE` 并按
  授权不可用处理）；新增 `load_grants_with_problems`，坏授权文件报 `E_IMPACT_GRANT_SHAPE`
  并计入 `E_IMPACT_GRANT_MISS` 的原因。`load_grants` 签名不变，既有调用方不受影响。
- 命令：`py -3 -m unittest tests.test_audit_impact_grant_gate` → 9 OK / 0；
  `py -3 dispatch/DRW-0016/T06/run_exit_commands.py` → 6 条全 0（`exit_commands.txt`）。

详细命令/退出码、status 前后通道表与 confirm/close 对照见同目录 `receipt.md`。

