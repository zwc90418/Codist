STATUS: done

# DRW-0016 rev4 注册报告

1. **已注册**：`drawing.validated` seq **236**，`revision=4`，`reason=scope`，
   `drawing_hash=17433b5f00a88fb1d331c3b0abe482ce83f82ee2aad081f5de5e41e74238423c`（前 8 位 `17433b5f`）；
   `drawings/DRW-0016.rev4.json` 与 `drawings/REGISTRY.json` 由 amend 按既有形状写入，
   `registry rebuild --check` 报「与账本一致：105 条」。scope 22 REQ / 23 AC、12 个任务、M6 未改。
2. **pin 与前提同步**：图级 `prd` 与 12 个 `tasks[].traces.prd` 全部换 PRD-0001 rev31
   （`f90f4a5e…`），`architecture.arch` 换 ARCH-0001 rev17（`aa524085…`）；12 个
   `prd_registered(PRD-0001,31)` 与 pin 两处事实一致。
3. **认领 AC-141**：REQ-115 有 AC-139 与 AC-141 两条 AC，rev3 只认领了前者。`scope.ac_refs`
   与 T01 `traces.ac_refs` 同时在 AC-140 之后加 AC-141；T01 边界扩到「cases 契约 +
   command/manual 边界判定」，模块职责与 authority 同步改名，新增 D-08（既有
   `tests/test_m5b_checks.py`，`infrastructure.owner=T01`，不用 `created`）。
4. **C-01 整步删除，C-05 接手**：`closure check` 按命令身份被 `_is_closure_run` 记成 `self_skipped`，
   换 milestone 也是自指；AC-140 证据由 C-04（`CasesExecution` c1…c8）与历史收口收据承担。
   C-05 跑 `tests.test_m5b_checks.ManualPolicy`，`expect` 逐条点名 AC-141/c1…c5；X-03、fail、
   `must_not` 与 §5 都补了对应禁令/反例。
5. **T02 对齐 c1…c6**：C-01 的 action/do/expect、X-01、fail、D-04 全部到 c1…c6，写明
   c5=缺三轴 `@1` 被拒、c6=合法 `@2` 的 `pass-with-notes` 可注册并转 P2 债；两个新测试方法
   点名由施工轮补。T02/C-05 的 `do` 改为读 rev31。
6. **T07/T08 跟 rev31**：T07 补 REQ-127 主体边界（评审者只读、worker 只 propose/argue、
   request/tick/argue/waive 由督导经 `codist.review` 按同一能力表落账）；T08 的「逐字节可复现」
   限定为「同一输入快照下报告本身的校验与序列化」。
7. **§5 与干跑记录**：§5 删掉 rev30 文本债，写清四处调整、12 条横切 AC 由 DRW-0019 承接
   （owner=supervisor、到期=M6 收口前、本图不认领）、EP-03 只登记不作为 M6 收口证据，并写明
   类级目标的静态边界；`dry-run.md` 追加 rev4 段，绑定 `17433b5f` 并逐条采纳/不采纳。
8. **两处合同预期与实测不同**：裸 `amend` 没有被拒——通道③（单边再升版、minor）已清 hold，
   不需要读授权时钟，所以没有用注入时钟的 wrapper，事件 `at` 是 CLI 写的真实墙钟
   （`2026-11-12T15:14:00.869Z`）；删 C-01 后 EP-03 的 invoke/e2e 被换成 `CasesExecution`
   测试，`closure check` 只留在 W-07/W-08 负例与 §5 说明。理由与残留见 rev4 收据 §4/§5。

**未证明**：AC-141 的 `ManualPolicy` 与 AC-132 的 c5/c6 方法仍待施工轮；`amend --now` 缺口仍在
（本轮未触发）；12 条横切 AC 待 DRW-0019。全量测试套件本轮未跑。

自评审：codex-r*.md（只读，未跑测试套件）
