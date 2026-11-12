STATUS: done

## 计数
- 3 个任务（T01/T02/T03）、**27 个步骤**（7/5/15）、**12 条 AC**、**8 个 case**（AC-27 c1–c4、AC-28 c1–c4）、16 条入口、16 条接线、4 个模块（review_debt / review_channel / doctor / plan）。
- `--stage list`：exit **0**，0 条 finding；`--stage full`：exit **0**，0 条 finding。

## 注册
- **已注册**：最终 **rev3**，`drawing.validated` **seq 239**，`reason=repair`，`drawing_hash=4216a19c…`；`ledger/HEAD.json` `last_seq=239`，末行 `object.rev=3`。
- 三版：rev1 seq237（`--stage full`，合同要求的 `revision: 1`）→ rev2 seq238（r1 修复）→ rev3 seq239（r2 修复）；rev1/rev2 事件、产物与占位都保留。
- **没有** `E_IMPACT_HOLD`：通道④按 `scope.milestones=["M5C","M6"]` 相交放行（授权 `scope.drawings` 只有 DRW-0016，machine 仍放行）；未改 grant/影响面，未生成 grant-draft。留督导确认是否收紧到逐图。
- `--stage full` 与 `amend` 都过；`registry rebuild --check` exit 0（108 条），REGISTRY 有 DRW-0019 rev1/2/3。

## 本图要新建/修改的实现面（供派工）
- 新建：`src/codist/findings.py`、`src/codist/rules.py`、`src/codist/prompts/review.md`、`src/codist/review_channel.py`（与 DRW-0016 T12 同文件）、`skills/codist-{router,requirements,prd,review,supervisor}/SKILL.md`。
- 修改：`src/codist/review_debt.py`、`src/codist/doctor.py`、`src/codist/plan.py`、`skills/codist-drawing/SKILL.md`（复用）。
- 测试：`tests/test_review_policy.py`、`tests/test_findings.py`、`tests/test_review_closure.py`、`tests/test_review_channel.py`、`tests/test_rules_injection.py`、`tests/test_skills_inventory.py`、`tests/test_plan_report.py`；`dispatch/M6/manual.jsonl`（督导填，证据）。
- 属主移交：review_debt←DRW-0014、review_channel←DRW-0016、doctor←DRW-0002（`handover[]`）。

## 自评审
- 3 轮（r1/r2/r3，均只读、未跑测试）：r1 P0/P1/P2/P3 = **0/0/5/2**；r2 = **0/0/4/1**；r3 = **0/0/1/1**。
- r3 后：P3（§5 旧 created 表述）已按正文修正，hash 不变；**最终 P0=0 / P1=0 / P2=1 / P3=0**。剩余 P2 是**跨图收口接缝**：`closure#run_cases`（DRW-0016 T12）→ `review_checks#gates`→`review_debt#closure_gate` 的委托链已写清，但真实调用点改动在 DRW-0016，本图无权改；修它需要 DRW-0016 T12 施工或下一轮 repair，不能在本图伪造。另有码表缺口（无 `E_SKILL_DRIFT`/`E_RULE_STALE`/`E_PROGRESS_STALE`）按合同绑已登记码并记在 receipt §5，建议下一轮登记。

## 边界
- **没碰** `prd/`、`arch/`、`src/`、`tests/`、`drawings/DRW-0016.md`、其它已注册图纸、Git；`ledger/` 与 `drawings/REGISTRY.json` 只有注册工具写入（rev1/2/3 三条事件）。
- 12 条 AC 一条都没实现：green 现在会失败、red 施工前保持失败；四条 manual AC 的人工半保留未验证。
- `py -m codist.drawing registry` 没有列表子命令（裸调用 exit 3）；用 `registry rebuild --check` + 直接读 REGISTRY 复核。
