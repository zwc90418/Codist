# DRW-0021 rev1 复审（第四轮）

第三轮（`dispatch/DRW-0021/codex-r3.md`）判 fail（P0=0，P1=0，P2=1，P3=2）。本轮改动：

- **P2（W-14）**：`dispatch.once → activation.require_active` 的负例改成真正的边内负例：
  `{python} -m unittest tests.activation.require_active.probe`（T03 的 `created` 覆盖该目录）。
  探针造一条 schema 非法的 `drawing.activated`（缺 `drawing.rev`），断言 `dispatch.once` 调
  `require_active` 时在**激活读取处**拒绝，绑 `E_LEDGER_SCHEMA`（已登记）。W-13 保留非督导
  `activate` 的写权限负例（`E_CAPABILITY`），不再用未激活冒充。
- **P3-1（教学首次基线）**：§5、T05 `must_not[0]`、T05 D-04 收据形状统一为「首次记录冷启动基线，
  后续必须给上轮对比」。
- **P3-2（九步→十步）**：§7.5 已改「T06 的十步回归」。

另：**上游 pin 在出图期间前移**。账本新增 `prd.registered` rev33 与 `arch.registered` rev19，
`E_ARCH_STALE` 的 fix 要求重钉最新已注册版本，本图已改钉
PRD rev33（`133accf1…`）/ ARCH rev19（`9377c816…`）；6 条 REQ、6 条 AC 与 36 个 case 的命令
逐字未变（已在 §2 写明前移原因）。三处上游阻塞仍在（`reviews/DRW-0021.rev1.placeholder.json`、
`arch/impacts/…rev33__…rev19.json`、`prd_revision.review_gate` 读不了 `@2` 的 PRD 记录）。

请复核上面 3 条是否闭环，并检查重钉后是否引入新的合同问题（`traces.prd`、`prerequisite`、
`scope` 与 pin 的一致性）。输出格式同前，最后给结论与 P0–P3 计数。
