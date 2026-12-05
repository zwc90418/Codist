STATUS: done

阶段：4 图纸（只做 M1）｜最后命令：`.\plugins\codist\bin\codist.cmd drawing check drawings/DRW-0001.md`｜退出码：0（rev3）｜下一步：`codist next` 已指向 dispatch（DRW-0001/T01）；本轮不派工，也不声称具备开工条件。

注册：是。`drawings/REGISTRY.json` 有 DRW-0001 rev1/rev2/rev3（rev3 当前，hash `fcf90ee7…`；rev1/rev2 是 r1/r2 评审修复的历史）。7 任务、64 步骤、22 交付物、13 入口、13 接线、10 REQ、13 AC、26 case、13 条负例、10 个夹具。

门禁：7 次调用 / 1 次非零。唯一失败是 rev1 首次 list：`E_STEP_INTENT 6`、`E_DONE_WHEN_NO_FAIL 7`、`E_STEP_CONSUMES_BEFORE_PRODUCE 26`、`W_ARTIFACT_UNUSED_EXEMPT 1`；改表达后 rev1/2/3 的 list+full 全 0，每次仅 `W_ARTIFACT_UNUSED_EXEMPT 1`。原始输出在 `run\_list*.out.txt`、`run\_full*.out.txt`；rev1 首次失败的原始输出被后续同名重定向覆盖，只剩 `run\gates.log` 补注与 progress 计数。

三件事：
1. `@7` 判据：`E_STEP_RED_NOT_TEST`、`E_WIRING_NO_NEGATIVE_CODE`、`E_WIRING_NEGATIVE_CODE_UNKNOWN`、`W_WIRING_NEGATIVE_REUSED`、`E_AC_CASE_UNPROVEN`、`E_STEP_CASE_UNKNOWN`、`E_CREATED_COVERAGE` 在 rev3 全部未出现（红步全 `-m unittest` + AssertionError；13 条 negative 各不同并绑 `E_FIELD_MISSING`；26 case 均被本任务 expect 点名）。但 `E_WIRING_NEGATIVE_CODE` 的“真实返回码”无法满足：`DRAWING_CODES` 没有账本码（`E_CAPABILITY`/`E_HEAD_MISMATCH`/`E_SEGMENT_TAMPERED`），只能统一填 `E_FIELD_MISSING`；这是合同缺口，不是图纸可修。
2. skill 教程：red 点名/断言、case 点名、负例绑码都有教；缺的是“e2e 必须等于 invoke”与“red 必须 unittest”合起来，真实 CLI 入口无法表达，只能把入口写成离线契约套件；另有 `DRAWING_CODES` 不含业务码、skill 的 `arch.id`/`task.scope` 写法与 schema 冲突、plugin `codist.cmd` 不写 `gates.log`。
3. “按教程写就过不了、按过门反推”的信号：EP=测试套件、统一 `E_FIELD_MISSING`、red expect 一次点名 c1/c2 而 green 逐 case（合法但教程无完整示例）。已写进 `docs\progress.md`、`dispatch\DRW-0001\dry-run.md` 与本报告。

自评审：3 轮。r1 `fail`（图纸 0/3/5）→ rev2；r2 `fail`（图纸 0/2/4）→ rev3；r3 `pass-with-notes`（图纸/文档 0/0/1，tool/skill 合同 0/1/3）。r3 指出的“10 个夹具 / rev2 残留”已在 r3 后修正（不改图纸），图纸/文档最终 0/0/0；外部 tool 合同 P1 仍未关闭。
